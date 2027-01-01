from pathlib import Path

from aws_cdk import Annotations, CfnOutput, Duration, RemovalPolicy, Stack
from aws_cdk import aws_apigatewayv2 as apigw
from aws_cdk import aws_certificatemanager as acm
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from aws_cdk import aws_route53 as route53
from aws_cdk import aws_route53_targets as targets
from aws_cdk.aws_apigatewayv2_integrations import HttpLambdaIntegration
from constructs import Construct

INFRA_DIR = Path(__file__).resolve().parent
REPO_DIR = INFRA_DIR.parent
BUILD_DIR = INFRA_DIR / "build"

# AWS's public account, not ours. It publishes the Lambda Web Adapter layer:
# https://github.com/awslabs/aws-lambda-web-adapter
AWS_WEB_ADAPTER_ACCOUNT = "753240598075"
WEB_ADAPTER_LAYER = "LambdaAdapterLayerArm64:30"


class StrongholdStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        domain: str | None = None,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        log_group = logs.LogGroup(
            self,
            "WebLogs",
            retention=logs.RetentionDays.TWO_WEEKS,
            removal_policy=RemovalPolicy.DESTROY,
        )

        web = lambda_.Function(
            self,
            "Web",
            runtime=lambda_.Runtime.PROVIDED_AL2023,
            architecture=lambda_.Architecture.ARM_64,
            handler="bootstrap",
            code=self._build_server(),
            memory_size=256,
            timeout=Duration.seconds(10),
            # Cost protection: at most this many copies run at once.
            reserved_concurrent_executions=5,
            log_group=log_group,
            # Turns Lambda events into normal HTTP requests on port 8080.
            layers=[
                lambda_.LayerVersion.from_layer_version_arn(
                    self,
                    "WebAdapter",
                    f"arn:aws:lambda:{self.region}:{AWS_WEB_ADAPTER_ACCOUNT}"
                    f":layer:{WEB_ADAPTER_LAYER}",
                )
            ],
            environment={"AWS_LWA_PORT": "8080"},
        )

        self._add_login_tables(web)

        api = apigw.HttpApi(
            self,
            "Api",
            api_name="stronghold",
            default_integration=HttpLambdaIntegration("WebIntegration", web),
            create_default_stage=False,
        )
        stage = apigw.HttpStage(
            self,
            "DefaultStage",
            http_api=api,
            stage_name="$default",
            auto_deploy=True,
            # Cost protection: requests per second, and the short burst allowed.
            throttle=apigw.ThrottleSettings(rate_limit=5, burst_limit=20),
        )

        CfnOutput(self, "Url", value=stage.url)

        if domain:
            self._add_domain(domain, api, stage)
        else:
            Annotations.of(self).add_warning_v2(
                "stronghold:noDomain",
                "No domain is set. Deploying now removes any custom domain "
                "this stack already has.",
            )

    def _add_login_tables(self, web: lambda_.Function) -> None:
        """Create the login tables and give the server only the access it needs."""
        # Cost protection: requests per second, for each table and index.
        billing = dynamodb.Billing.on_demand(
            max_read_request_units=25, max_write_request_units=10
        )

        people = dynamodb.TableV2(
            self,
            "People",
            partition_key=_string_key("username"),
            billing=billing,
            # Accounts can't be recreated, so keep them even if the stack is
            # destroyed, and allow restoring to an earlier point in time.
            removal_policy=RemovalPolicy.RETAIN,
            deletion_protection=True,
            point_in_time_recovery_specification=(
                dynamodb.PointInTimeRecoverySpecification(
                    point_in_time_recovery_enabled=True
                )
            ),
        )

        # DynamoDB can take days to delete expired items, so the server must
        # also check expiresAt in the two tables below.
        sessions = dynamodb.TableV2(
            self,
            "Sessions",
            partition_key=_string_key("tokenHash"),
            billing=billing,
            time_to_live_attribute="expiresAt",
            # Finds every session to end when someone resets their password.
            # personId holds the username for now.
            global_secondary_indexes=[
                dynamodb.GlobalSecondaryIndexPropsV2(
                    index_name="byPerson",
                    partition_key=_string_key("personId"),
                    projection_type=dynamodb.ProjectionType.KEYS_ONLY,
                    max_read_request_units=25,
                    max_write_request_units=10,
                )
            ],
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Invite links and password reset links.
        links = dynamodb.TableV2(
            self,
            "Links",
            partition_key=_string_key("tokenHash"),
            billing=billing,
            time_to_live_attribute="expiresAt",
            removal_policy=RemovalPolicy.DESTROY,
        )

        people.grant(web, "dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem")
        sessions.grant(
            web,
            "dynamodb:GetItem",
            "dynamodb:PutItem",
            "dynamodb:DeleteItem",
            "dynamodb:Query",
        )
        # Only an admin command creates links. UpdateItem is left out too,
        # because it creates an item that doesn't exist.
        links.grant(web, "dynamodb:GetItem", "dynamodb:DeleteItem")

        web.add_environment("PEOPLE_TABLE", people.table_name)
        web.add_environment("SESSIONS_TABLE", sessions.table_name)
        web.add_environment("LINKS_TABLE", links.table_name)

    def _add_domain(
        self, domain: str, api: apigw.HttpApi, stage: apigw.HttpStage
    ) -> None:
        """Serve the app at a subdomain of an existing Route 53 hosted zone."""
        # stronghold.example.com belongs to the example.com zone.
        domain = domain.strip().rstrip(".")
        zone_name = domain.partition(".")[2]
        if "." not in zone_name:
            raise ValueError(
                "domain must be a subdomain of a hosted zone, such as "
                f"stronghold.example.com, but got {domain!r}"
            )

        zone = route53.HostedZone.from_lookup(self, "Zone", domain_name=zone_name)
        certificate = acm.Certificate(
            self,
            "Certificate",
            domain_name=domain,
            validation=acm.CertificateValidation.from_dns(zone),
        )
        domain_name = apigw.DomainName(
            self, "DomainName", domain_name=domain, certificate=certificate
        )
        apigw.ApiMapping(
            self, "DomainMapping", api=api, domain_name=domain_name, stage=stage
        )
        route53.ARecord(
            self,
            "DomainRecord",
            zone=zone,
            record_name=domain,
            target=route53.RecordTarget.from_alias(
                targets.ApiGatewayv2DomainProperties(
                    domain_name.regional_domain_name,
                    domain_name.regional_hosted_zone_id,
                )
            ),
        )
        CfnOutput(self, "DomainUrl", value=f"https://{domain}/")

    def _build_server(self) -> lambda_.Code:
        """Compile the Go server for Lambda, which runs a file named bootstrap."""
        return lambda_.Code.from_custom_command(
            str(BUILD_DIR),
            [
                "env",
                "GOOS=linux",
                "GOARCH=arm64",
                "CGO_ENABLED=0",
                "go",
                "-C",
                str(REPO_DIR),
                "build",
                "-trimpath",
                "-buildvcs=false",
                "-o",
                str(BUILD_DIR / "bootstrap"),
                ".",
            ],
        )


def _string_key(name: str) -> dynamodb.Attribute:
    return dynamodb.Attribute(name=name, type=dynamodb.AttributeType.STRING)

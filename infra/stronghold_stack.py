from pathlib import Path

from aws_cdk import CfnOutput, Duration, RemovalPolicy, Stack
from aws_cdk import aws_apigatewayv2 as apigw
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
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
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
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

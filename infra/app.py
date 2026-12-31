import os

import aws_cdk as cdk

from stronghold_stack import StrongholdStack

app = cdk.App()

# The account and region come from the signed-in AWS profile, so neither is
# stored in this repo.
StrongholdStack(
    app,
    "Stronghold",
    # Set in cdk.context.json, which isn't committed. See the README.
    domain=app.node.try_get_context("domain"),
    env=cdk.Environment(
        account=os.getenv("CDK_DEFAULT_ACCOUNT"),
        region=os.getenv("CDK_DEFAULT_REGION"),
    ),
)

app.synth()

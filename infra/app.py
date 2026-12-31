import os

import aws_cdk as cdk

from stronghold_stack import StrongholdStack

app = cdk.App()

# The account and region come from the signed-in AWS profile, so neither is
# stored in this repo.
StrongholdStack(
    app,
    "Stronghold",
    env=cdk.Environment(
        account=os.getenv("CDK_DEFAULT_ACCOUNT"),
        region=os.getenv("CDK_DEFAULT_REGION"),
    ),
)

app.synth()

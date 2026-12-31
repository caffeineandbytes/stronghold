# Stronghold

A mobile-friendly web app for logging gym climbing sessions, built with Go and DynamoDB.

Status: early development. See [docs/plan.md](docs/plan.md).

## Run locally

You need [Go](https://go.dev/doc/install) 1.27.5 or newer.

```sh
go run .
```

Open <http://localhost:8080>. Press Ctrl+C to stop the server, and restart it after changing any code.

The server accepts connections from other devices on your network, so you can also open it on a phone using your computer's network address.

## Test

```sh
go test ./...
```

## Deploy to AWS

The app runs on AWS Lambda behind API Gateway. The AWS resources are defined with CDK in `infra/`.

You also need:

- [Node.js](https://nodejs.org/), which the `cdk` command runs on
- Python 3.10 or newer
- The [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html), signed in with `aws login`. Don't use the root user.

Install the `cdk` command and the Python packages:

```sh
npm install -g aws-cdk
cd infra
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Run the remaining commands from `infra/`. To check the setup without changing anything in AWS:

```sh
cdk synth
```

Once per AWS account and region, create the resources CDK needs to deploy. This includes a deployment role with admin access by default:

```sh
cdk bootstrap
```

Review the changes, then deploy:

```sh
cdk diff
cdk deploy
```

The deploy prints the app's public URL. AWS may charge for what you use, so set a budget alert first.

To remove the app from AWS:

```sh
cdk destroy
```

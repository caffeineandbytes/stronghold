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

The database tests use [DynamoDB Local](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.html), which runs in [Docker](https://docs.docker.com/get-started/get-docker/). They don't need an AWS account.

With Docker running, start the database:

```sh
docker run --rm -d --name stronghold-dynamodb -p 127.0.0.1:8000:8000 amazon/dynamodb-local
```

Run all the tests:

```sh
AWS_ENDPOINT_URL_DYNAMODB=http://localhost:8000 go test ./...
```

Each database test creates its own table and deletes it afterward. Without `AWS_ENDPOINT_URL_DYNAMODB`, `go test ./...` skips the database tests.

Stop the database when you're done. This erases everything in it:

```sh
docker stop stronghold-dynamodb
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

### Use a custom domain (optional)

The domain must be a subdomain of a Route 53 hosted zone in the same AWS account. To use `stronghold.example.com`, the hosted zone would be `example.com`.

Create `infra/cdk.context.json`, or add this setting to it if it already exists:

```json
{
  "domain": "stronghold.example.com"
}
```

Git ignores this file, because CDK also saves account details in it. Keep it: deploying without the `domain` setting removes the custom domain. `cdk context --clear` erases the setting too, so add it back before you deploy again.

Then run `cdk diff` and `cdk deploy` again. The deploy creates the HTTPS certificate and DNS records, and can take several minutes.

### Remove the app

To remove the app from AWS:

```sh
cdk destroy
```

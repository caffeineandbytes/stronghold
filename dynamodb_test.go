package main

import (
	"context"
	"crypto/rand"
	"net/url"
	"os"
	"testing"

	"github.com/aws/aws-sdk-go-v2/aws"
	"github.com/aws/aws-sdk-go-v2/credentials"
	"github.com/aws/aws-sdk-go-v2/service/dynamodb"
	"github.com/aws/aws-sdk-go-v2/service/dynamodb/types"
)

// newTestDB connects to DynamoDB Local. It skips the test if no address is set,
// and never uses real AWS credentials.
func newTestDB(t *testing.T) *dynamodb.Client {
	t.Helper()

	endpoint := os.Getenv("AWS_ENDPOINT_URL_DYNAMODB")
	if endpoint == "" {
		t.Skip("set AWS_ENDPOINT_URL_DYNAMODB to run tests against DynamoDB Local")
	}

	u, err := url.Parse(endpoint)
	if err != nil {
		t.Fatal(err)
	}
	switch u.Hostname() {
	case "localhost", "127.0.0.1", "::1":
	default:
		t.Fatalf("AWS_ENDPOINT_URL_DYNAMODB must point to this computer, got %q", endpoint)
	}

	return dynamodb.New(dynamodb.Options{
		BaseEndpoint: aws.String(endpoint),
		Region:       "us-west-2",
		Credentials:  credentials.NewStaticCredentialsProvider("test", "test", ""),
	})
}

// newPeopleTable creates an empty People table for one test, points
// PEOPLE_TABLE at it, and deletes it when the test ends.
func newPeopleTable(t *testing.T, db *dynamodb.Client) {
	t.Helper()

	// Keep the key in step with the People table in infra/stronghold_stack.py.
	name := "PeopleTest-" + rand.Text()
	_, err := db.CreateTable(t.Context(), &dynamodb.CreateTableInput{
		TableName:   aws.String(name),
		BillingMode: types.BillingModePayPerRequest,
		AttributeDefinitions: []types.AttributeDefinition{
			{AttributeName: aws.String("username"), AttributeType: types.ScalarAttributeTypeS},
		},
		KeySchema: []types.KeySchemaElement{
			{AttributeName: aws.String("username"), KeyType: types.KeyTypeHash},
		},
	})
	if err != nil {
		t.Fatalf("create test table: %v", err)
	}

	t.Cleanup(func() {
		// t.Context() is already canceled when cleanup runs.
		_, err := db.DeleteTable(context.Background(), &dynamodb.DeleteTableInput{
			TableName: aws.String(name),
		})
		if err != nil {
			t.Errorf("delete test table: %v", err)
		}
	})

	t.Setenv("PEOPLE_TABLE", name)
}

package main

import (
	"context"
	"errors"
	"os"

	"github.com/aws/aws-sdk-go-v2/aws"
	"github.com/aws/aws-sdk-go-v2/feature/dynamodb/attributevalue"
	"github.com/aws/aws-sdk-go-v2/service/dynamodb"
	"github.com/aws/aws-sdk-go-v2/service/dynamodb/types"
)

type Person struct {
	Username     string `dynamodbav:"username"`
	PasswordHash string `dynamodbav:"passwordHash"`
	DateJoined   string `dynamodbav:"dateJoined"`
}

var errUsernameTaken = errors.New("username is taken")

func savePerson(ctx context.Context, db *dynamodb.Client, p Person) error {
	person, err := attributevalue.MarshalMap(p)
	if err != nil {
		return err
	}

	table := aws.String(os.Getenv("PEOPLE_TABLE"))
	_, err = db.PutItem(ctx, &dynamodb.PutItemInput{
		TableName: table, Item: person, ConditionExpression: aws.String("attribute_not_exists(username)"),
	})
	var conditionFailed *types.ConditionalCheckFailedException
	if errors.As(err, &conditionFailed) {
		return errUsernameTaken
	}
	if err != nil {
		return err
	}

	return nil
}

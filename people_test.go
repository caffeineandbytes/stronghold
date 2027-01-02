package main

import (
	"errors"
	"testing"
)

func TestSavePerson(t *testing.T) {
	db := newTestDB(t)
	newPeopleTable(t, db)

	person := Person{
		Username:     "sam",
		PasswordHash: "23rfwdsf3213e",
		DateJoined:   "2027-01-01",
	}

	err := savePerson(t.Context(), db, person)
	if err != nil {
		t.Fatal(err)
	}

	err = savePerson(t.Context(), db, person)
	if !errors.Is(err, errUsernameTaken) {
		t.Errorf("second save: got %v, want %v", err, errUsernameTaken)
	}
}

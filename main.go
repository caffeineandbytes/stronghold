package main

import (
	"io"
	"log"
	"net/http"
)

func main() {
	http.HandleFunc("GET /{$}", hello)

	log.Fatal(http.ListenAndServe(":8080", nil))
}

func hello(w http.ResponseWriter, req *http.Request) {
	io.WriteString(w, "Hello from Stronghold\n")
}

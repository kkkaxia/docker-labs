// A small web server that says which container answered.
package main

import (
	"fmt"
	"log"
	"net/http"
	"os"
	"time"
)

// version is set by the linker: go build -ldflags "-X main.version=1.0.0"
var version = "unknown"

func page(w http.ResponseWriter, r *http.Request) {
	hostname, _ := os.Hostname()
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	fmt.Fprintf(w, "<h1>Server information</h1>\n<p>Client: %s<br>Hostname: %s<br>Version: %s</p>\n", r.RemoteAddr, hostname, version)
}

// healthy asks the running server for its page. An image without a shell has no curl or wget to do it.
func healthy() bool {
	client := http.Client{Timeout: 2 * time.Second}
	answer, err := client.Get("http://127.0.0.1:8080/")
	if err != nil {
		return false
	}
	defer answer.Body.Close()
	return answer.StatusCode == http.StatusOK
}

func main() {
	if len(os.Args) > 1 && os.Args[1] == "-health" {
		if !healthy() {
			os.Exit(1)
		}
		return
	}
	http.HandleFunc("GET /{$}", page)
	server := http.Server{Addr: ":8080", ReadHeaderTimeout: 5 * time.Second}
	log.Fatal(server.ListenAndServe())
}

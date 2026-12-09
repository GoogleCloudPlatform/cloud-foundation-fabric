// Copyright 2026 Google LLC
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//      http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

package main

import (
	"crypto/rand"
	"crypto/rsa"
	"encoding/json"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

func TestHandleJITConfig(t *testing.T) {
	key, err := rsa.GenerateKey(rand.Reader, 2048)
	if err != nil {
		t.Fatalf("generate RSA key: %v", err)
	}

	var gotJITReq map[string]any
	ghServer := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/app/installations/999/access_tokens":
			if !strings.HasPrefix(r.Header.Get("Authorization"), "Bearer ") {
				t.Errorf("missing Bearer JWT")
			}
			w.WriteHeader(http.StatusCreated)
			_, _ = w.Write([]byte(`{"token":"ghs_mock_install_token"}`))
		case "/orgs/test-org/actions/runners/generate-jitconfig":
			if r.Header.Get("Authorization") != "Bearer ghs_mock_install_token" {
				t.Errorf("unexpected auth header: %s", r.Header.Get("Authorization"))
			}
			if err := json.NewDecoder(r.Body).Decode(&gotJITReq); err != nil {
				t.Errorf("decode jit req: %v", err)
			}
			w.WriteHeader(http.StatusCreated)
			_, _ = w.Write([]byte(`{"encoded_jit_config":"bW9jay1qaXQtY29uZmln"}`))
		default:
			http.NotFound(w, r)
		}
	}))
	defer ghServer.Close()

	b := &broker{
		cfg: config{
			apiURL:         ghServer.URL,
			appID:          "12345",
			installationID: "999",
			org:            "test-org",
			runnerGroupID:  2,
			runnerLabels:   []string{"self-hosted", "cloud-run"},
		},
		httpClient: ghServer.Client(),
		logger:     slog.New(slog.NewJSONHandler(io.Discard, nil)),
		privateKey: key,
	}

	req := httptest.NewRequest(http.MethodPost, "/jit-config", nil)
	rec := httptest.NewRecorder()
	b.handleJITConfig(rec, req)

	if rec.Code != http.StatusOK {
		t.Fatalf("expected 200, got %d: %s", rec.Code, rec.Body.String())
	}

	var resp jitResponse
	if err := json.NewDecoder(rec.Body).Decode(&resp); err != nil {
		t.Fatalf("decode response: %v", err)
	}
	if resp.EncodedJITConfig != "bW9jay1qaXQtY29uZmln" {
		t.Fatalf("unexpected encoded_jit_config: %q", resp.EncodedJITConfig)
	}
	if !strings.HasPrefix(resp.RunnerName, "cloud-run-") {
		t.Fatalf("unexpected runner_name: %q", resp.RunnerName)
	}
	if gotJITReq["runner_group_id"] != float64(2) {
		t.Fatalf("expected runner_group_id=2, got %v", gotJITReq["runner_group_id"])
	}
}

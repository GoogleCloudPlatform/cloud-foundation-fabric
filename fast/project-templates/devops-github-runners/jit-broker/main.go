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
	"bytes"
	"context"
	"crypto"
	"crypto/rand"
	"crypto/rsa"
	"crypto/sha256"
	"crypto/x509"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"encoding/pem"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"strconv"
	"strings"
	"syscall"
	"time"
)

type config struct {
	apiURL         string
	appID          string
	installationID string
	org            string
	port           string
	privateKeyPath string
	runnerGroupID  int
	runnerLabels   []string
}

type broker struct {
	cfg        config
	httpClient *http.Client
	logger     *slog.Logger
	privateKey *rsa.PrivateKey
}

type jitResponse struct {
	EncodedJITConfig string `json:"encoded_jit_config"`
	RunnerName       string `json:"runner_name"`
}

func loadConfig() (config, error) {
	reqEnv := func(name string) (string, error) {
		v := strings.TrimSpace(os.Getenv(name))
		if v == "" {
			return "", fmt.Errorf("missing required env var %s", name)
		}
		return v, nil
	}

	org, err := reqEnv("GITHUB_ORG")
	if err != nil {
		return config{}, err
	}
	appID, err := reqEnv("GITHUB_APP_ID")
	if err != nil {
		return config{}, err
	}
	installID, err := reqEnv("GITHUB_APP_INSTALLATION_ID")
	if err != nil {
		return config{}, err
	}

	groupID := 1
	if raw := strings.TrimSpace(os.Getenv("RUNNER_GROUP_ID")); raw != "" {
		groupID, err = strconv.Atoi(raw)
		if err != nil || groupID < 1 {
			return config{}, fmt.Errorf("invalid RUNNER_GROUP_ID: %q", raw)
		}
	}

	rawLabels := os.Getenv("RUNNER_LABELS")
	if strings.TrimSpace(rawLabels) == "" {
		rawLabels = "self-hosted,cloud-run"
	}
	var labels []string
	for _, part := range strings.Split(rawLabels, ",") {
		if trimmed := strings.TrimSpace(part); trimmed != "" {
			labels = append(labels, trimmed)
		}
	}
	if len(labels) == 0 {
		return config{}, errors.New("RUNNER_LABELS must contain at least one label")
	}

	keyPath := strings.TrimSpace(os.Getenv("GITHUB_APP_PRIVATE_KEY_PATH"))
	if keyPath == "" {
		keyPath = "/secrets/github-app-private-key"
	}

	apiURL := strings.TrimRight(strings.TrimSpace(os.Getenv("GITHUB_API_URL")), "/")
	if apiURL == "" {
		apiURL = "https://api.github.com"
	}

	port := strings.TrimSpace(os.Getenv("PORT"))
	if port == "" {
		port = "8080"
	}

	return config{
		apiURL:         apiURL,
		appID:          appID,
		installationID: installID,
		org:            org,
		port:           port,
		privateKeyPath: keyPath,
		runnerGroupID:  groupID,
		runnerLabels:   labels,
	}, nil
}

func loadRSAPrivateKey(path string) (*rsa.PrivateKey, error) {
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil, fmt.Errorf("read private key: %w", err)
	}
	block, _ := pem.Decode(raw)
	if block == nil {
		return nil, errors.New("invalid PEM data in private key file")
	}
	if key, err := x509.ParsePKCS1PrivateKey(block.Bytes); err == nil {
		return key, nil
	}
	parsed, err := x509.ParsePKCS8PrivateKey(block.Bytes)
	if err != nil {
		return nil, fmt.Errorf("parse RSA private key (PKCS1/PKCS8): %w", err)
	}
	rsaKey, ok := parsed.(*rsa.PrivateKey)
	if !ok {
		return nil, errors.New("private key is not an RSA key")
	}
	return rsaKey, nil
}

func (b *broker) signAppJWT(now time.Time) (string, error) {
	header, err := json.Marshal(map[string]string{
		"alg": "RS256",
		"typ": "JWT",
	})
	if err != nil {
		return "", err
	}
	payload, err := json.Marshal(map[string]any{
		"iat": now.Add(-30 * time.Second).Unix(),
		"exp": now.Add(60 * time.Second).Unix(),
		"iss": b.cfg.appID,
	})
	if err != nil {
		return "", err
	}

	signingInput := base64.RawURLEncoding.EncodeToString(header) + "." +
		base64.RawURLEncoding.EncodeToString(payload)
	digest := sha256.Sum256([]byte(signingInput))
	sig, err := rsa.SignPKCS1v15(rand.Reader, b.privateKey, crypto.SHA256, digest[:])
	if err != nil {
		return "", fmt.Errorf("sign JWT: %w", err)
	}
	return signingInput + "." + base64.RawURLEncoding.EncodeToString(sig), nil
}

func (b *broker) githubPost(ctx context.Context, path, token string, body any) ([]byte, error) {
	var bodyReader io.Reader
	if body != nil {
		buf, err := json.Marshal(body)
		if err != nil {
			return nil, err
		}
		bodyReader = bytes.NewReader(buf)
	}

	req, err := http.NewRequestWithContext(ctx, http.MethodPost, b.cfg.apiURL+path, bodyReader)
	if err != nil {
		return nil, err
	}
	req.Header.Set("Accept", "application/vnd.github+json")
	req.Header.Set("Authorization", "Bearer "+token)
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("User-Agent", "cloud-run-jit-broker")
	req.Header.Set("X-GitHub-Api-Version", "2022-11-28")

	resp, err := b.httpClient.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()

	respBody, err := io.ReadAll(io.LimitReader(resp.Body, 1<<20))
	if err != nil {
		return nil, err
	}
	if resp.StatusCode < 200 || resp.StatusCode >= 300 {
		return nil, fmt.Errorf("github API %s returned HTTP %d", path, resp.StatusCode)
	}
	return respBody, nil
}

func generateRunnerName() (string, error) {
	buf := make([]byte, 8)
	if _, err := rand.Read(buf); err != nil {
		return "", err
	}
	return "cloud-run-" + hex.EncodeToString(buf), nil
}

func (b *broker) handleHealthz(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
		return
	}
	w.Header().Set("Content-Type", "application/json")
	_, _ = w.Write([]byte(`{"status":"ok"}`))
}

func (b *broker) handleJITConfig(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
		return
	}

	appJWT, err := b.signAppJWT(time.Now().UTC())
	if err != nil {
		b.logger.Error("failed to sign GitHub App JWT", "error", err)
		http.Error(w, "internal error", http.StatusInternalServerError)
		return
	}

	tokenPath := fmt.Sprintf("/app/installations/%s/access_tokens", b.cfg.installationID)
	tokenBody, err := b.githubPost(r.Context(), tokenPath, appJWT, map[string]any{})
	if err != nil {
		b.logger.Error("failed to mint installation token", "error", err)
		http.Error(w, "upstream auth error", http.StatusBadGateway)
		return
	}
	var tokenResp struct {
		Token string `json:"token"`
	}
	if err := json.Unmarshal(tokenBody, &tokenResp); err != nil || tokenResp.Token == "" {
		b.logger.Error("invalid installation token response")
		http.Error(w, "upstream auth error", http.StatusBadGateway)
		return
	}

	runnerName, err := generateRunnerName()
	if err != nil {
		b.logger.Error("failed to generate runner name", "error", err)
		http.Error(w, "internal error", http.StatusInternalServerError)
		return
	}

	jitPath := fmt.Sprintf("/orgs/%s/actions/runners/generate-jitconfig", b.cfg.org)
	jitReq := map[string]any{
		"name":            runnerName,
		"runner_group_id": b.cfg.runnerGroupID,
		"labels":          b.cfg.runnerLabels,
		"work_folder":     "_work",
	}
	jitBody, err := b.githubPost(r.Context(), jitPath, tokenResp.Token, jitReq)
	if err != nil {
		b.logger.Error("failed to generate JIT config", "runner_name", runnerName, "error", err)
		http.Error(w, "upstream jitconfig error", http.StatusBadGateway)
		return
	}
	var ghJIT struct {
		EncodedJITConfig string `json:"encoded_jit_config"`
	}
	if err := json.Unmarshal(jitBody, &ghJIT); err != nil || ghJIT.EncodedJITConfig == "" {
		b.logger.Error("invalid JIT config response", "runner_name", runnerName)
		http.Error(w, "upstream jitconfig error", http.StatusBadGateway)
		return
	}

	b.logger.Info("issued ephemeral JIT config",
		"runner_name", runnerName,
		"org", b.cfg.org,
		"runner_group_id", b.cfg.runnerGroupID,
	)

	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(jitResponse{
		EncodedJITConfig: ghJIT.EncodedJITConfig,
		RunnerName:       runnerName,
	})
}

func main() {
	logger := slog.New(slog.NewJSONHandler(os.Stdout, nil))

	cfg, err := loadConfig()
	if err != nil {
		logger.Error("configuration error", "error", err)
		os.Exit(1)
	}

	key, err := loadRSAPrivateKey(cfg.privateKeyPath)
	if err != nil {
		logger.Error("private key load error", "error", err)
		os.Exit(1)
	}

	b := &broker{
		cfg:        cfg,
		httpClient: &http.Client{Timeout: 15 * time.Second},
		logger:     logger,
		privateKey: key,
	}

	mux := http.NewServeMux()
	mux.HandleFunc("/healthz", b.handleHealthz)
	mux.HandleFunc("/jit-config", b.handleJITConfig)

	srv := &http.Server{
		Addr:              ":" + cfg.port,
		Handler:           mux,
		ReadHeaderTimeout: 5 * time.Second,
	}

	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGTERM, syscall.SIGINT)
	defer stop()

	go func() {
		logger.Info("starting JIT broker", "port", cfg.port, "org", cfg.org)
		if err := srv.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
			logger.Error("server error", "error", err)
			os.Exit(1)
		}
	}()

	<-ctx.Done()
	logger.Info("shutting down JIT broker")
	shutdownCtx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	_ = srv.Shutdown(shutdownCtx)
}

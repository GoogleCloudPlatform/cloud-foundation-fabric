psa_configs = [{
  ranges = {
    bar = "172.16.100.0/24"
  }
  peered_domains = [
    "short.example.",
    "apis.nonprod.gcp.example.internal."
  ]
  peered_domains_names = {
    "apis.nonprod.gcp.example.internal." = "apis-nonprod-gcp-example"
    "short.example."                     = null
  }
}]

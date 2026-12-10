name       = "my-chat-app"
project_id = "test-project"
location   = "eu"
data_stores_configs = {
  data-store-1 = {
    solution_types = ["SOLUTION_TYPE_CHAT"]
  }
}
engines_configs = {
  data_store_ids = ["data-store-1"]
  chat_engine_config = {
    company_name = "Example"
    agent_config = {
      security_settings_config = {
        create = true
      }
    }
  }
}
chat_agent_security_configs = {
  redaction_strategy = "REDACT_WITH_SERVICE"
  redaction_scope    = "REDACT_DISK_STORAGE"
  audio_export_settings = {
    audio_export_pattern   = "export"
    audio_format           = "OGG"
    enable_audio_redaction = true
    gcs_bucket_config = {
      id = "existing-audio-bucket"
    }
  }
  dlp_inspect_template = {
    name = "custom-inspect"
    info_types = {
      EMAIL_ADDRESS = {}
    }
    custom_info_types = {
      SECRET_WORD = {
        dictionary = {
          words_list = ["alpha", "beta"]
        }
      }
    }
    limits = {
      max_findings_per_item    = 100
      max_findings_per_request = 500
    }
    rule_sets = {
      r1 = {
        info_types = {
          EMAIL_ADDRESS = {}
        }
        rules = {
          hotword_rule = {
            hotword_regex = {
              pattern = "email"
            }
            proximity = {
              window_before = 20
            }
          }
        }
      }
    }
  }
  dlp_deidentify_template = {
    display_name = "custom-deidentify"
    info_type_transformations = {
      transformations = [
        {
          info_types = [{ name = "EMAIL_ADDRESS" }]
          primitive_transformation = {
            redact_config = true
          }
        },
        {
          info_types = [{ name = "SECRET_WORD" }]
          primitive_transformation = {
            character_mask_config = {
              masking_character = "*"
              number_to_mask    = 4
            }
          }
        }
      ]
    }
  }
}

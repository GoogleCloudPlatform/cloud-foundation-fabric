name       = "my-chat-app"
project_id = "test-project"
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
  dlp_inspect_template = {
    info_types = {
      PHONE_NUMBER = {}
    }
  }
  dlp_deidentify_template = {
    image_transformations = {
      transforms = [
        {
          all_info_types = true
          redaction_color = {
            blue  = 0.1
            green = 0.2
            red   = 0.3
          }
        }
      ]
    }
  }
}

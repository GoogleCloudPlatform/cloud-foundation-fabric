# None

<!-- markdownlint-disable MD036 -->

## Properties

*additional properties: false*

- ⁺**name**: *string*
- **skill**: *string*
- **network**: *string*
  <br>*default: offline*, *enum: ['offline', 'live']*
- **agent_model**: *string*
- **evaluator_model**: *string*
- **tmpdir**: *object*
  <br>*additional properties: false*
  - **link_paths**: *array*
    - items: *string*
- **timeout**: *integer*
  <br>*default: 60*
- **env**: *array*
  - items: *string*
- **rubric**: *object*
  <br>*additional properties: false*
  - **checkable_criteria**: *array*
    - items: *string*
  - **shallow_tells**: *array*
    - items: *string*
  - **broken_tells**: *array*
    - items: *string*
- **steps**: *array*
  - items: *object*
    <br>*additional properties: false*
    - ⁺**user_input**: *string*
    - ⁺**expected_outcome**: *string*
- **persona**: *object*
  <br>*additional properties: false*
  - **initial_user_input**: *string*
  - ⁺**context**: *string*
  - **max_turns**: *integer*
    <br>*default: 30*
  - ⁺**success_criteria**: *object*
    <br>*additional properties: false*
    - **llm_checks**: *array*
      - items: *string*
    - **flow_contains**: *array*
      - items: *string*
    - **files_exist**: *array*
      - items: *string*
    - **files_contain**: *object*
      - **`.*`**: *array*
        - items: *string*
    - **tool_calls_contain**: *object*
      - **`.*`**: *array*
        - items: *string*
    - **verify_commands**: *array*
      - items: *string*

## Definitions

(process_definition
  "{" @start
  "}" @end) @indent

(workflow_definition
  "{" @start
  "}" @end) @indent

(agent_definition
  "{" @start
  "}" @end) @indent

(record_definition
  "{" @start
  "}" @end) @indent

(enum_definition
  "{" @start
  "}" @end) @indent

(params_definition
  "{" @start
  "}" @end) @indent

(output_definition
  "{" @start
  "}" @end) @indent

(block
  "{" @start
  "}" @end) @indent

(closure
  "{" @start
  "}" @end) @indent

(list
  "[" @start
  "]" @end) @indent

(map
  "[" @start
  "]" @end) @indent

(parenthesized_expression
  "(" @start
  ")" @end) @indent

(argument_list
  "(" @start
  ")" @end) @indent

(parameters
  "(" @start
  ")" @end) @indent

(process_tuple_input
  "(" @start
  ")" @end) @indent

(process_record_input
  "(" @start
  ")" @end) @indent

(input_section
  "input" @start) @indent

(stage_section
  "stage" @start) @indent

(output_section
  "output" @start) @indent

(topic_section
  "topic" @start) @indent

(when_section
  "when" @start) @indent

(stub_section
  "stub" @start) @indent

(prompt_section
  "prompt" @start) @indent

(take_section
  "take" @start) @indent

(main_section
  "main" @start) @indent

(emit_section
  "emit" @start) @indent

(publish_section
  "publish" @start) @indent

(on_complete_section
  "onComplete" @start) @indent

(on_error_section
  "onError" @start) @indent

(script_section
  ["script" "shell" "exec"] @start) @indent

(if_statement) @start.if
(try_statement) @start.try


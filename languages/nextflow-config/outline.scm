(process_definition
  "process" @context
  name: (identifier) @name) @item

(workflow_definition
  "workflow" @context
  name: (identifier) @name) @item

(workflow_definition
  !name
  "workflow" @name) @item

(agent_definition
  "agent" @context
  name: (identifier) @name) @item

(function_definition
  "def" @context
  name: (identifier) @name) @item

(function_definition
  .
  return_type: (type) @context
  name: (identifier) @name) @item

(record_definition
  "record" @context
  name: (identifier) @name) @item

(enum_definition
  "enum" @context
  name: (identifier) @name) @item

(params_definition "params" @name) @item
(output_definition "output" @name) @item

(call_expression
  function: (member_expression
    object: (identifier) @_workflow @context
    "." @context
    property: (identifier) @name)
  (#eq? @_workflow "workflow")
  (#any-of? @name "onComplete" "onError")) @item

(assignment
  left: (member_expression
    object: (identifier) @_workflow @context
    "." @context
    property: (identifier) @name)
  right: (closure)
  (#eq? @_workflow "workflow")
  (#any-of? @name "onComplete" "onError")) @item


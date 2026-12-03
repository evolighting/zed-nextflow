(process_definition) @function.around

(process_definition
  "{"
  (_)* @function.inside
  "}")

(agent_definition) @function.around

(agent_definition
  "{"
  (_)* @function.inside
  "}")

(function_definition) @function.around

(function_definition
  body: (block
    "{"
    (_)* @function.inside
    "}"))

(workflow_definition) @class.around

(workflow_definition
  "{"
  (_)* @class.inside
  "}")

(record_definition) @class.around

(record_definition
  "{"
  (_)* @class.inside
  "}")

(enum_definition) @class.around

(enum_definition
  "{"
  (_)* @class.inside
  "}")

(line_comment)+ @comment.around
(block_comment) @comment.around


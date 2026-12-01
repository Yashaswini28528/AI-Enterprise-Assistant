import ast
import operator


_ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _evaluate_node(node):

    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value

        raise ValueError("Invalid number")

    if isinstance(node, ast.BinOp):
        operator_type = type(node.op)

        if operator_type not in _ALLOWED_OPERATORS:
            raise ValueError("Operator not allowed")

        if isinstance(node.op, ast.Pow):
            if abs(_evaluate_node(node.right)) > 100:
                raise ValueError("Exponent too large")

            left = _evaluate_node(node.left)

            if abs(left) > 1_000_000:
                raise ValueError("Number too large")

            return operator.pow(left, _evaluate_node(node.right))

        left = _evaluate_node(node.left)
        right = _evaluate_node(node.right)

        return _ALLOWED_OPERATORS[operator_type](left, right)

    if isinstance(node, ast.UnaryOp):
        operator_type = type(node.op)

        if operator_type not in _ALLOWED_OPERATORS:
            raise ValueError("Operator not allowed")

        return _ALLOWED_OPERATORS[operator_type](
            _evaluate_node(node.operand)
        )

    raise ValueError("Invalid expression")


def calculate(expression: str):

    try:
        tree = ast.parse(expression, mode="eval")

        result = _evaluate_node(tree.body)

        return str(result)

    except Exception:
        return "Unable to calculate the expression."

def get_available_tools():

    return [
        {
            "name": "calculate",
            "description": "Calculate a mathematical expression.",
            "parameters": {
                "expression": "string"
            }
        }
    ]


def execute_tool(tool_name: str, arguments: dict):

    if tool_name == "calculate":

        expression = arguments.get("expression", "")

        if not isinstance(expression, str):
            return "Invalid expression."

        if len(expression) > 200:
            return "Expression too long."

        return calculate(expression)

    return "Tool not found."
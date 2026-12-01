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
        if len(expression) > 200:
            return "Expression too long."

        tree = ast.parse(expression, mode="eval")

        nodes = list(ast.walk(tree))

        if len(nodes) > 50:
            return "Expression too complex."

        return str(_evaluate_node(tree.body))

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
        },
        {
            "name": "employee_count",
            "description": "Get the total number of employees.",
            "parameters": {}
        },
        {
            "name": "department_summary",
            "description": "Get the number of employees grouped by department.",
            "parameters": {}
        }
    ]


def execute_tool(tool_name: str, arguments: dict, db=None):

    if tool_name == "calculate":

        expression = arguments.get("expression", "")

        if not isinstance(expression, str):
            return "Invalid expression."

        if len(expression) > 200:
            return "Expression too long."

        return calculate(expression)

    if tool_name in {"employee_count", "department_summary"}:

        if db is None:
            return "Database session unavailable."

        from structured_data_service import (
            get_employee_count,
            get_employee_department_summary
        )

        if tool_name == "employee_count":
            return str(get_employee_count(db))

        if tool_name == "department_summary":
            return str(get_employee_department_summary(db))

    return "Tool not found."
from sqlalchemy.orm import Session
from sqlalchemy import func

from models import Employee


def get_employee_department_summary(db: Session):

    results = db.query(
        Employee.department,
        func.count(Employee.id)
    ).group_by(
        Employee.department
    ).all()

    return [
        {
            "department": department or "Unassigned",
            "employee_count": count
        }
        for department, count in results
    ]


def get_employee_count(db: Session):

    return db.query(Employee).count()
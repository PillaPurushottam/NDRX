"""Workflows package for NDR conversation workflows."""

from .base import WorkflowContext, WorkflowResult, BaseWorkflow
from .not_reachable import NotReachableWorkflow
from .address_issue import AddressIssueWorkflow
from .future_delivery import FutureDeliveryWorkflow
from .refused import RefusedWorkflow
from .cod_not_ready import CodNotReadyWorkflow

# Map reason_code -> workflow class
REASON_TO_WORKFLOW = {
    "CUSTOMER_NOT_REACHABLE": NotReachableWorkflow,
    "ADDRESS_ISSUE": AddressIssueWorkflow,
    "FUTURE_DELIVERY_REQUESTED": FutureDeliveryWorkflow,
    "CUSTOMER_REFUSED": RefusedWorkflow,
    "COD_NOT_READY": CodNotReadyWorkflow,
}


def get_workflow(reason_code: str):
    return REASON_TO_WORKFLOW.get(reason_code)


__all__ = [
    "WorkflowContext",
    "WorkflowResult",
    "BaseWorkflow",
    "NotReachableWorkflow",
    "AddressIssueWorkflow",
    "FutureDeliveryWorkflow",
    "RefusedWorkflow",
    "CodNotReadyWorkflow",
    "REASON_TO_WORKFLOW",
    "get_workflow",
]

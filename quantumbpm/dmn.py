"""DMN deploy and evaluation client. Async-first, scoped to a single project."""

from __future__ import annotations

import asyncio
from typing import Any, Awaitable, Callable, Sequence
from uuid import UUID

from quantumbpm.api.default_api import DefaultApi
from quantumbpm.api_client import ApiClient
from quantumbpm.models.batch_evaluate_design_request import BatchEvaluateDesignRequest
from quantumbpm.models.batch_evaluation_response import BatchEvaluationResponse
from quantumbpm.models.create_definition_request import CreateDefinitionRequest
from quantumbpm.models.definition import Definition
from quantumbpm.models.evaluate_design_request import EvaluateDesignRequest
from quantumbpm.models.evaluate_stored_request import EvaluateStoredRequest
from quantumbpm.models.evaluation_result import EvaluationResult

from quantumbpm.variables import Vars

DmnResult = dict[str, EvaluationResult]


class DmnClient:
    """
    Deploys and evaluates DMN definitions in a single project. ``refresh`` is
    awaited before every API call to put a current bearer token on ``api_client``.
    """

    def __init__(
        self,
        api_client: ApiClient,
        project_id: str | UUID,
        *,
        refresh: Callable[[], Awaitable[None]] | None = None,
    ) -> None:
        self._api = DefaultApi(api_client)
        self._refresh = refresh
        self._project_id = UUID(project_id) if isinstance(project_id, str) else project_id

    async def _run(self, fn: Any, *args: Any) -> Any:
        if self._refresh is not None:
            await self._refresh()
        return await asyncio.to_thread(fn, *args)

    async def create_definition(self, name: str, xml: str) -> Definition:
        """
        Save DMN XML as a draft, which is not evaluable until
        ``deploy_definition`` deploys it. XML identical to the latest deployed
        version of its ``<definitions id>`` is refused with 409.
        """
        body = CreateDefinitionRequest(name=name, xml=xml)
        return await self._run(self._api.create_definition, self._project_id, body)

    async def deploy_definition(self, definition_id: str | UUID) -> Definition:
        """
        Deploy a draft and return it with the version it got. A draft
        identical to the latest deployed version is refused with 409.
        """
        did = UUID(definition_id) if isinstance(definition_id, str) else definition_id
        return await self._run(self._api.deploy_definition, self._project_id, did)

    async def evaluate(
        self,
        definitions_id: str,
        vars: Vars,
        *,
        version: int | None = None,
        decisions: Sequence[str] | None = None,
        decision_services: Sequence[str] | None = None,
        business_id: str | None = None,
    ) -> DmnResult:
        """
        Run a stored DMN definition identified by its DMN XML
        ``<definitions id="…">`` value. Stable across versions, addressable
        from the BPMN model.
        """
        body = EvaluateStoredRequest(
            context=vars.to_feel_context(),
            version=version,
            decisions=list(decisions) if decisions is not None else None,
            decisionServices=list(decision_services) if decision_services is not None else None,
            businessId=business_id,
        )
        return await self._run(
            self._api.evaluate_by_definitions_id,
            self._project_id,
            definitions_id,
            body,
            version,
        )

    async def evaluate_design(
        self,
        xml: str,
        vars: Vars,
        *,
        decisions: Sequence[str] | None = None,
        decision_services: Sequence[str] | None = None,
        additional_xmls: Sequence[str] | None = None,
    ) -> DmnResult:
        """
        Run ad-hoc DMN XML against an input context. The XML is not stored;
        useful for "evaluate while editing" flows.
        """
        body = EvaluateDesignRequest(
            xml=xml,
            context=vars.to_feel_context(),
            decisions=list(decisions) if decisions is not None else None,
            decisionServices=list(decision_services) if decision_services is not None else None,
            additionalXMLs=list(additional_xmls) if additional_xmls is not None else None,
        )
        return await self._run(self._api.evaluate_design, body)

    async def evaluate_design_batch(
        self,
        xml: str,
        rows: Sequence[Vars],
    ) -> BatchEvaluationResponse:
        """Evaluate the same XML against many input rows in one request."""
        body = BatchEvaluateDesignRequest(
            xml=xml,
            inputs=[r.to_dict() for r in rows],
        )
        return await self._run(self._api.evaluate_design_batch, body)

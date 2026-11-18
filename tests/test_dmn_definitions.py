"""DmnClient.create_definition and deploy_definition call the project endpoints."""

import asyncio
from unittest.mock import MagicMock
from uuid import UUID

from quantumbpm import DmnClient

PROJECT_ID = UUID("00000000-0000-0000-0000-000000000001")
DEFINITION_ID = UUID("7f6c4a2e-0b1d-4c3e-9f8a-1b2c3d4e5f60")


def make_client():
    c = DmnClient(MagicMock(), PROJECT_ID)
    c._api = MagicMock()
    return c


def test_create_definition_sends_name_and_xml():
    c = make_client()
    draft = MagicMock()
    c._api.create_definition.return_value = draft

    assert asyncio.run(c.create_definition("rating.dmn", "<definitions/>")) is draft

    project_id, body = c._api.create_definition.call_args.args
    assert project_id == PROJECT_ID
    assert body.name == "rating.dmn"
    assert body.xml == "<definitions/>"


def test_deploy_definition_accepts_a_string_id():
    c = make_client()
    deployed = MagicMock()
    c._api.deploy_definition.return_value = deployed

    assert asyncio.run(c.deploy_definition(str(DEFINITION_ID))) is deployed

    assert c._api.deploy_definition.call_args.args == (PROJECT_ID, DEFINITION_ID)

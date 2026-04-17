import json
from typing import Any
from unittest import mock
from unittest.mock import Mock

import pytest
import responses

from ssb_collector_client.collector import CollectorClient
from ssb_collector_client.collector import running_tasks
from ssb_collector_client.collector import start
from ssb_collector_client.collector import stop

collector_test_url = "https://mock-collector.no/tasks"
collector_test_url_stop = "https://mock-collector.no/tasks/1234"
fake_token = "123456789"


@mock.patch("ssb_collector_client.collector.AuthClient")
@responses.activate
def test_collector_client_start_201_response(auth_client_mock: Mock) -> None:
    auth_client_mock.fetch_personal_token.return_value = fake_token
    specification: dict[str, str] = {}
    worker_id = "abcd"
    collector_response = f"""{{
        "workerId": "{worker_id}"
    }}"""
    responses.add(
        responses.PUT, collector_test_url, json=collector_response, status=201
    )

    client = CollectorClient(collector_test_url)
    response = client.start(specification)

    assert json.loads(response.json())["workerId"] == worker_id
    assert len(responses.calls) == 1


@mock.patch("ssb_collector_client.collector.AuthClient")
@responses.activate
def test_collector_client_running_tasks_200_response(auth_client_mock: Mock) -> None:
    auth_client_mock.fetch_personal_token.return_value = fake_token
    collector_response: dict[str, str] = {}
    responses.add(
        responses.GET, collector_test_url, json=collector_response, status=200
    )

    client = CollectorClient(collector_test_url)
    client.running_tasks()

    assert len(responses.calls) == 1


@mock.patch("ssb_collector_client.collector.AuthClient")
@responses.activate
def test_collector_client_stop_200_response(auth_client_mock: Mock) -> None:
    auth_client_mock.fetch_personal_token.return_value = fake_token
    collector_response: dict[str, str] = {}
    responses.add(
        responses.DELETE, collector_test_url_stop, json=collector_response, status=200
    )

    client = CollectorClient(collector_test_url)
    client.stop(1234)

    assert len(responses.calls) == 1


@mock.patch("ssb_collector_client.collector.AuthClient")
@responses.activate
def test_collector_client_stop_400_response(auth_client_mock: Mock) -> None:
    """Test that stop handles 400 response gracefully."""
    auth_client_mock.fetch_personal_token.return_value = fake_token
    collector_response: dict[str, str] = {}
    responses.add(
        responses.DELETE, collector_test_url_stop, json=collector_response, status=400
    )

    client = CollectorClient(collector_test_url)
    response = client.stop(1234)

    assert response.status_code == 400
    assert len(responses.calls) == 1


@pytest.mark.parametrize(
    ("method_name", "response_method", "url", "kwargs"),
    [
        ("start", responses.PUT, collector_test_url, {"specification": {}}),
        ("running_tasks", responses.GET, collector_test_url, {}),
        ("stop", responses.DELETE, collector_test_url_stop, {"task_id": 1234}),
    ],
)
@mock.patch("ssb_collector_client.collector.AuthClient")
@responses.activate
def test_collector_client_skip_keycloak_token_omits_authorization_header(
    auth_client_mock: Mock,
    method_name: str,
    response_method: str,
    url: str,
    kwargs: dict[str, object],
) -> None:
    responses.add(response_method, url, json={}, status=200)

    client = CollectorClient(collector_test_url, skip_keycloak_token=True)
    response = getattr(client, method_name)(**kwargs)

    assert response.status_code == 200
    auth_client_mock.fetch_personal_token.assert_not_called()
    assert "Authorization" not in responses.calls[0].request.headers


@pytest.mark.parametrize(
    ("function", "response_method", "url", "args"),
    [
        (start, responses.PUT, collector_test_url, ({},)),
        (running_tasks, responses.GET, collector_test_url, ()),
        (stop, responses.DELETE, collector_test_url_stop, (1234,)),
    ],
)
@mock.patch("ssb_collector_client.collector.AuthClient")
@responses.activate
def test_module_helpers_skip_keycloak_token_omits_authorization_header(
    auth_client_mock: Mock,
    function: Any,
    response_method: str,
    url: str,
    args: tuple[object, ...],
) -> None:
    status = 201 if response_method == responses.PUT else 200
    responses.add(response_method, url, json={}, status=status)

    response = function(collector_test_url, *args, skip_keycloak_token=True)

    assert response.status_code == status
    auth_client_mock.fetch_personal_token.assert_not_called()
    assert "Authorization" not in responses.calls[0].request.headers

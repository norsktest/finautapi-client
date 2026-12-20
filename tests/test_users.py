"""Tests for the user resource.

users.lookup() mirrors the server's POST user/lookup/
(finautapi/api/users.py, FIN-734): the persnr goes in the JSON body, the
answer is the user's id and encoded_userid, and 404 means "none of your
users has this persnr".
"""
import json

import pytest
import responses

from finautapi_client import FinAutAPIClient
from finautapi_client.exceptions import PermissionDeniedError

BASE = 'https://api.norsktest.no/finautapi/v1/'
URL = BASE + 'user/lookup/'


@pytest.fixture
def client():
    responses.add(responses.POST, 'https://api.norsktest.no/o/token/',
                  json={'access_token': 't', 'expires_in': 3600})
    return FinAutAPIClient('test_id', 'test_secret')


def _lookup_calls():
    return [c for c in responses.calls if c.request.url.startswith(URL)]


@responses.activate
def test_lookup_posts_persnr_in_the_body(client):
    found = {'id': BASE + 'user/7/', 'encoded_userid': 'abc'}
    responses.add(responses.POST, URL, json=found)

    assert client.users.lookup('21042099829') == found
    [call] = _lookup_calls()
    assert call.request.url == URL  # no query string
    assert json.loads(call.request.body) == {'persnr': '21042099829'}


@responses.activate
def test_lookup_not_found_is_none(client):
    responses.add(responses.POST, URL, status=404,
                  json={'detail': 'No user of yours has this persnr.'})

    assert client.users.lookup('01010112345') is None


@responses.activate
def test_lookup_other_errors_raise(client):
    responses.add(responses.POST, URL, status=403, json={'detail': 'nope'})

    with pytest.raises(PermissionDeniedError):
        client.users.lookup('21042099829')

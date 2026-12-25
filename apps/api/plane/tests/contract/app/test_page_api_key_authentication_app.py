# Copyright (c) 2023-present Plane Software, Inc. and contributors
# SPDX-License-Identifier: AGPL-3.0-only
# See the LICENSE file for details.

import pytest
from rest_framework import status

from plane.db.models import Page, Project, ProjectMember, ProjectPage


def _pages_url(workspace, project):
    return f"/api/workspaces/{workspace.slug}/projects/{project.id}/pages/"


def _make_project(workspace, identifier):
    return Project.objects.create(
        name=f"Project {identifier}",
        identifier=identifier,
        workspace=workspace,
    )


@pytest.mark.contract
class TestPageApiKeyAuthentication:
    @pytest.mark.django_db
    def test_api_token_can_list_and_create_pages_for_member_project(
        self,
        api_key_client,
        api_token,
        workspace,
        mock_celery,
    ):
        project = _make_project(workspace, "PAPI")
        ProjectMember.objects.create(
            workspace=workspace,
            project=project,
            member=api_token.user,
            role=20,
        )
        url = _pages_url(workspace, project)

        list_response = api_key_client.get(url)
        create_response = api_key_client.post(
            url,
            {"name": "API-created page", "description_html": "<p>Created through an API token.</p>"},
            format="json",
        )

        assert list_response.status_code == status.HTTP_200_OK
        assert create_response.status_code == status.HTTP_201_CREATED
        page = Page.objects.get(id=create_response.data["id"])
        assert page.owned_by == api_token.user
        assert ProjectPage.objects.filter(page=page, project=project, deleted_at__isnull=True).exists()

    @pytest.mark.django_db
    def test_api_token_is_rejected_without_project_membership(self, api_key_client, workspace):
        project = _make_project(workspace, "NOPE")

        response = api_key_client.get(_pages_url(workspace, project))

        assert response.status_code == status.HTTP_403_FORBIDDEN

    @pytest.mark.django_db
    def test_session_authentication_still_lists_project_pages(self, session_client, create_user, workspace):
        project = _make_project(workspace, "SESS")
        ProjectMember.objects.create(
            workspace=workspace,
            project=project,
            member=create_user,
            role=20,
        )

        response = session_client.get(_pages_url(workspace, project))

        assert response.status_code == status.HTTP_200_OK

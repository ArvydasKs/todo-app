from uuid import uuid4

import pytest

from _support import create_task, delete_test_account, register_and_login


@pytest.fixture(params=("chromium", "edge", "firefox", "webkit"))
def compatibility_browser(request, playwright):
    browser_type = playwright.chromium if request.param == "edge" else getattr(playwright, request.param)
    instance = browser_type.launch(channel="msedge") if request.param == "edge" else browser_type.launch()
    yield instance
    instance.close()


@pytest.fixture
def authenticated_page(compatibility_browser):
    page = compatibility_browser.new_page()
    register_and_login(page)
    yield page

    delete_test_account(page)
    page.close()


def test_register_login_and_create_task(authenticated_page):
    task_title = create_task(authenticated_page)
    authenticated_page.get_by_role("heading", name=task_title).wait_for(state="visible")


def test_create_and_complete_task(authenticated_page):
    task_title = create_task(authenticated_page)
    task_heading = authenticated_page.get_by_role("heading", name=task_title)
    task_heading.wait_for(state="visible")
    task_item = authenticated_page.locator(".task-item").filter(has=task_heading)
    task_item.locator("button.secondary").click()

    completed_task = authenticated_page.locator(".task-item.completed").filter(
        has=authenticated_page.get_by_role("heading", name=task_title)
    )
    completed_task.wait_for(state="visible")


def test_create_and_delete_task(authenticated_page):
    task_title = create_task(authenticated_page)
    task_heading = authenticated_page.get_by_role("heading", name=task_title)
    task_heading.wait_for(state="visible")
    task_item = authenticated_page.locator(".task-item").filter(has=task_heading)
    task_item.locator("button.danger").click()
    task_heading.wait_for(state="detached")


def test_create_and_delete_category(authenticated_page):
    page = authenticated_page
    category_name = f"E2E kategorija {uuid4().hex[:8]}"
    page.get_by_role("link", name="Kategorijos").click()
    page.locator("#category-name").fill(category_name)
    page.locator(".task-form button.secondary").click()

    category_heading = page.get_by_role("heading", name=category_name)
    category_heading.wait_for(state="visible")
    category_item = page.locator(".task-item").filter(has=category_heading)
    category_item.locator("button.danger").click()
    category_heading.wait_for(state="detached")


def test_authenticated_pages_open(authenticated_page):
    page = authenticated_page
    page.get_by_role("link", name="Kategorijos").click()
    page.get_by_role("heading", name="Mano kategorijos").wait_for(state="visible")

    page.get_by_role("link", name="Kalendorius").click()
    page.locator("#calendar-grid").wait_for(state="visible")

    page.get_by_role("link", name="Nustatymai").click()
    page.get_by_role("heading", name="Paskyros nustatymai").wait_for(state="visible")



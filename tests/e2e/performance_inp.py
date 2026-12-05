from statistics import quantiles
from urllib.request import urlopen

import pytest

from _support import (
    BASE_URL,
    delete_task_by_title,
    delete_test_account,
    register_and_login,
    seed_tasks,
)


WEB_VITALS_URL = "https://unpkg.com/web-vitals@6.2.3/dist/web-vitals.iife.js"
INP_RUNS = 10
INP_LIMIT_MS = 200
TASK_COUNTS = (10, 200)
CPU_RATES = (1, 4, 6)
ACTIONS = ("create_task", "filter_tasks", "calendar_render")


@pytest.fixture(scope="session")
def web_vitals_script():
    with urlopen(WEB_VITALS_URL, timeout=30) as response:
        return response.read().decode("utf-8")


@pytest.fixture
def edge_authenticated_page(playwright):
    browser = playwright.chromium.launch(channel="msedge")
    page = browser.new_page()
    register_and_login(page)
    yield page

    delete_test_account(page)
    page.close()
    browser.close()


@pytest.mark.parametrize("action", ACTIONS, ids=ACTIONS)
@pytest.mark.parametrize("task_count", TASK_COUNTS, ids=lambda count: f"{count}-tasks")
@pytest.mark.parametrize("cpu_rate", CPU_RATES, ids=lambda rate: f"cpu-{rate}x")
def test_inp_p75_for_actions(
    edge_authenticated_page,
    web_vitals_script,
    action,
    task_count,
    cpu_rate,
):
    page = edge_authenticated_page
    medium_task_title = seed_tasks(page, task_count)
    cdp = page.context.new_cdp_session(page)
    samples = []

    try:
        for run in range(INP_RUNS):
            cdp.send("Emulation.setCPUThrottlingRate", {"rate": cpu_rate})
            if action == "calendar_render":
                page.goto(f"{BASE_URL}/calendar", wait_until="domcontentloaded")
                page.locator("#calendar-grid").wait_for(state="visible")
                page.wait_for_function(
                    "(count) => document.querySelectorAll('#calendar-grid .task-chip').length === count",
                    arg=task_count,
                )
                page.evaluate("prevMonth()")
            else:
                page.goto(f"{BASE_URL}/", wait_until="domcontentloaded")
                page.locator("#tasks-section").wait_for(state="visible")
                page.wait_for_function(
                    "(count) => document.querySelectorAll('#tasks-list .task-item').length === count",
                    arg=task_count,
                )

            created_title = None
            if action == "create_task":
                created_title = f"INP create {task_count} {cpu_rate} {run}"
                page.locator("#task-title").fill(created_title)

            page.add_script_tag(content=web_vitals_script)
            page.evaluate(
                """() => {
                    webVitals.onINP(
                        metric => console.info(`__INP__${metric.value}`),
                        { reportAllChanges: true }
                    );
                }"""
            )

            with page.expect_console_message(
                predicate=lambda message: message.text.startswith("__INP__"),
                timeout=10000,
            ) as metric_message:
                if action == "create_task":
                    page.locator("#tasks-section button.secondary").first.click()
                    page.get_by_role("heading", name=created_title).wait_for(state="visible")
                elif action == "filter_tasks":
                    page.locator("#filter-medium").click()
                    page.get_by_role("heading", name=medium_task_title).wait_for(state="detached")
                else:
                    page.locator(".tasks-header button.secondary").nth(1).click()
                    page.wait_for_function(
                        "(count) => document.querySelectorAll('#calendar-grid .task-chip').length === count",
                        arg=task_count,
                    )

            samples.append(
                float(metric_message.value.text.removeprefix("__INP__"))
            )
            if created_title:
                delete_task_by_title(page, created_title)
    finally:
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
        cdp.detach()

    p75 = quantiles(samples, n=4, method="inclusive")[2]
    requirement = "informational" if cpu_rate == 6 else f"limit {INP_LIMIT_MS} ms"
    print(
        f"INP p75 action={action}, tasks={task_count}, CPU={cpu_rate}x "
        f"({requirement}, {len(samples)} runs): {p75:.1f} ms"
    )
    if cpu_rate != 6:
        assert p75 <= INP_LIMIT_MS, (
            f"INP p75 for {action} with {task_count} tasks at {cpu_rate}x CPU "
            f"was {p75:.1f} ms; expected <= {INP_LIMIT_MS} ms"
        )

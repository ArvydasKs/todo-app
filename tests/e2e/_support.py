import os
from uuid import uuid4


BASE_URL = os.getenv("PLAYWRIGHT_TEST_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


def register_and_login(page):
    username = f"e2e_{uuid4().hex[:12]}"
    page.goto(f"{BASE_URL}/")
    page.wait_for_url(f"{BASE_URL}/login")
    page.locator(".tabs .tab").nth(1).click()
    page.locator("#reg-username").fill(username)
    page.locator("#reg-email").fill(f"{username}@example.com")
    page.locator("#reg-password").fill("E2e-test-password-123")
    page.locator("#register-form button").click()
    page.locator("#login-username").fill(username)
    page.locator("#login-password").fill("E2e-test-password-123")
    page.locator("#login-form button").click()
    page.wait_for_url(f"{BASE_URL}/")
    page.locator("#tasks-section").wait_for(state="visible")


def delete_test_account(page):
    status = page.evaluate(
        """async () => {
            const response = await fetch('/auth/me', {
                method: 'DELETE',
                headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
            });
            return response.status;
        }"""
    )
    assert status == 200


def create_task(page):
    task_title = f"E2E užduotis {uuid4().hex[:8]}"
    page.locator("#task-title").fill(task_title)
    page.locator("#tasks-section button.secondary").first.click()
    return task_title


def seed_tasks(page, count):
    prefix = f"INP dataset {uuid4().hex[:8]}"
    created_count = page.evaluate(
        """async ({ count, prefix }) => {
            const token = localStorage.getItem('token');
            const dueDate = new Date();
            dueDate.setDate(15);
            dueDate.setHours(12, 0, 0, 0);
            const priorities = ['medium', 'low', 'high'];
            let created = 0;

            for (let offset = 0; offset < count; offset += 20) {
                const batch = Array.from(
                    { length: Math.min(20, count - offset) },
                    (_, index) => {
                        const taskIndex = offset + index;
                        return fetch('/tasks/', {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/json',
                                Authorization: `Bearer ${token}`
                            },
                            body: JSON.stringify({
                                title: `${prefix} ${taskIndex}`,
                                priority: priorities[taskIndex % priorities.length],
                                due_date: dueDate.toISOString()
                            })
                        });
                    }
                );
                const responses = await Promise.all(batch);
                if (responses.some(response => !response.ok)) {
                    throw new Error('Failed to seed INP tasks');
                }
                created += responses.length;
            }

            return created;
        }""",
        {"count": count, "prefix": prefix},
    )
    assert created_count == count
    return f"{prefix} 0"


def delete_task_by_title(page, title):
    status = page.evaluate(
        """async title => {
            const response = await fetch('/tasks/', {
                headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
            });
            if (!response.ok) throw new Error('Failed to load tasks for cleanup');

            const task = (await response.json()).find(item => item.title === title);
            if (!task) throw new Error(`Created task not found: ${title}`);

            const deletion = await fetch(`/tasks/${task.id}`, {
                method: 'DELETE',
                headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
            });
            return deletion.status;
        }""",
        title,
    )
    assert status == 200

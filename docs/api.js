(function () {
  const configuredUrl = window.TASK_API_BASE_URL.trim();
  const isLocalHost = ["localhost", "127.0.0.1"].includes(window.location.hostname);
  const baseUrl = configuredUrl
    ? configuredUrl.replace(/\/+$/, "")
    : isLocalHost
      ? `${window.location.origin}/api`
      : "https://your-backend.example.com/api";

  async function request(path, options) {
    let response;
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 8000);
    try {
      response = await fetch(`${baseUrl}${path}`, {
        headers: { "Content-Type": "application/json" },
        ...options,
        signal: controller.signal,
      });
    } catch (error) {
      throw new Error(
        `Can't reach the task API at ${baseUrl}. Start the Flask server or configure TASK_API_BASE_URL.`,
      );
    } finally {
      window.clearTimeout(timeout);
    }

    let payload;
    try {
      payload = await response.json();
    } catch (error) {
      throw new Error("The API returned an unreadable response.");
    }
    if (!response.ok) {
      throw new Error(payload.error || `Request failed (${response.status}).`);
    }
    return payload;
  }

  window.TaskAPI = {
    baseUrl,
    getTasks: (query = "") => request(`/tasks${query}`),
    getCategories: () => request("/categories"),
    getSummary: () => request("/summary"),
    createTask: (task) => request("/tasks", { method: "POST", body: JSON.stringify(task) }),
    updateTask: (id, task) => request(`/tasks/${id}`, { method: "PUT", body: JSON.stringify(task) }),
    updateStatus: (id, status) => request(`/tasks/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),
    deleteTask: (id) => request(`/tasks/${id}`, { method: "DELETE" }),
  };
})();

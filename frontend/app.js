(function () {
  const page = document.body.dataset.page;
  const formatter = new Intl.DateTimeFormat("en", { month: "short", day: "numeric" });
  const statusLabels = { todo: "To do", in_progress: "In progress", done: "Done" };
  const icons = {
    add: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>',
    arrow: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14m-6-6 6 6-6 6"/></svg>',
  };

  function showError(message) {
    const region = document.querySelector("#global-error");
    if (!region) return;
    region.textContent = message;
    region.hidden = false;
  }

  function clearError() {
    const region = document.querySelector("#global-error");
    if (region) region.hidden = true;
  }

  function dateLabel(value) {
    if (!value) return "No due date";
    return formatter.format(new Date(`${value}T12:00:00`));
  }

  function taskRow(task, actions = false) {
    const statusClass = task.status.replace("_", "-");
    return `<article class="task-row">
      <div class="task-check ${task.status === "done" ? "is-done" : ""}" aria-hidden="true">${task.status === "done" ? "✓" : ""}</div>
      <div class="task-main">
        <h3>${escapeHtml(task.title)}</h3>
        <p>${escapeHtml(task.description || "No description")}</p>
        <div class="task-meta">
          <span class="category-pill" style="--category-color:${escapeHtml(task.category_color || "#7057ff")}">${escapeHtml(task.category_name || "Uncategorized")}</span>
          <span class="priority priority-${escapeHtml(task.priority)}">${escapeHtml(task.priority)}</span>
          <span class="task-date">${dateLabel(task.due_date)}</span>
        </div>
      </div>
      <span class="status-pill status-${statusClass}">${statusLabels[task.status] || task.status}</span>
      ${actions ? `<div class="row-actions">
        <button class="icon-button" data-edit="${task.id}" aria-label="Edit ${escapeHtml(task.title)}" title="Edit task">✎</button>
        <button class="icon-button" data-delete="${task.id}" aria-label="Delete ${escapeHtml(task.title)}" title="Delete task">×</button>
      </div>` : ""}
    </article>`;
  }

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (character) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[character]);
  }

  async function loadDashboard() {
    const summary = await TaskAPI.getSummary();
    document.querySelector("#stat-total").textContent = summary.total;
    document.querySelector("#stat-progress").textContent = summary.in_progress;
    document.querySelector("#stat-done").textContent = summary.done;
    document.querySelector("#stat-open").textContent = summary.todo;
    const rate = summary.total ? Math.round((summary.done / summary.total) * 100) : 0;
    document.querySelector("#completion-rate").textContent = `${rate}%`;
    document.querySelector("#completion-bar").style.width = `${rate}%`;
    const list = document.querySelector("#upcoming-list");
    list.innerHTML = summary.upcoming.length
      ? summary.upcoming.map((task) => taskRow(task)).join("")
      : '<div class="empty-state">You are all caught up. Enjoy the breathing room.</div>';
  }

  async function loadTasks() {
    clearError();
    const params = new URLSearchParams();
    const status = document.querySelector("#filter-status").value;
    const category = document.querySelector("#filter-category").value;
    const search = document.querySelector("#search-tasks").value.trim();
    if (status) params.set("status", status);
    if (category) params.set("category_id", category);
    if (search) params.set("search", search);
    const query = params.toString();
    const tasks = await TaskAPI.getTasks(query ? `?${query}` : "");
    document.querySelector("#task-count").textContent = `${tasks.length} ${tasks.length === 1 ? "task" : "tasks"}`;
    document.querySelector("#task-list").innerHTML = tasks.length
      ? tasks.map((task) => taskRow(task, true)).join("")
      : '<div class="empty-state">No tasks match these filters. Try changing your search or add a new task.</div>';
  }

  async function populateCategories() {
    const categories = await TaskAPI.getCategories();
    const filters = document.querySelector("#filter-category");
    const formOptions = document.querySelector("#task-category");
    if (filters) {
      filters.innerHTML = '<option value="">All projects</option>' + categories.map(
        (category) => `<option value="${category.id}">${escapeHtml(category.name)}</option>`,
      ).join("");
    }
    if (formOptions) {
      formOptions.innerHTML = categories.map(
        (category) => `<option value="${category.id}">${escapeHtml(category.name)}</option>`,
      ).join("");
    }
    return categories;
  }

  function bindTaskForm() {
    const dialog = document.querySelector("#task-dialog");
    const form = document.querySelector("#task-form");
    const openButton = document.querySelector("#add-task");
    const closeButton = document.querySelector("#close-dialog");
    const cancelButton = document.querySelector("#cancel-dialog");

    function openTask(task) {
      form.reset();
      form.elements.id.value = task ? task.id : "";
      form.elements.title.value = task ? task.title : "";
      form.elements.description.value = task ? task.description : "";
      form.elements.status.value = task ? task.status : "todo";
      form.elements.priority.value = task ? task.priority : "medium";
      form.elements.due_date.value = task ? task.due_date || "" : "";
      if (task) form.elements.category_id.value = task.category_id;
      document.querySelector("#dialog-title").textContent = task ? "Edit task" : "Create a task";
      dialog.showModal();
      form.elements.title.focus();
    }

    openButton?.addEventListener("click", () => openTask());
    closeButton?.addEventListener("click", () => dialog.close());
    cancelButton?.addEventListener("click", () => dialog.close());

    form?.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (!form.reportValidity()) return;
      clearError();
      const id = form.elements.id.value;
      const payload = {
        title: form.elements.title.value.trim(),
        description: form.elements.description.value.trim(),
        status: form.elements.status.value,
        priority: form.elements.priority.value,
        due_date: form.elements.due_date.value || null,
        category_id: Number(form.elements.category_id.value),
      };
      try {
        if (id) await TaskAPI.updateTask(id, payload);
        else await TaskAPI.createTask(payload);
        dialog.close();
        await loadTasks();
      } catch (error) {
        showError(error.message);
      }
    });

    document.querySelector("#task-list")?.addEventListener("click", async (event) => {
      const editButton = event.target.closest("[data-edit]");
      const deleteButton = event.target.closest("[data-delete]");
      if (editButton) {
        try {
          const task = await TaskAPI.getTasks();
          const selected = task.find((item) => item.id === Number(editButton.dataset.edit));
          if (selected) openTask(selected);
        } catch (error) {
          showError(error.message);
        }
      }
      if (deleteButton) {
        const id = deleteButton.dataset.delete;
        if (!window.confirm("Delete this task? This cannot be undone.")) return;
        try {
          await TaskAPI.deleteTask(id);
          await loadTasks();
        } catch (error) {
          showError(error.message);
        }
      }
    });
  }

  async function loadBoard() {
    const [tasks, categories] = await Promise.all([
      TaskAPI.getTasks(),
      TaskAPI.getCategories(),
    ]);
    const board = document.querySelector("#project-grid");
    board.innerHTML = categories.map((category) => {
      const categoryTasks = tasks.filter((task) => task.category_id === category.id);
      return `<article class="project-card">
        <div class="project-card-heading">
          <span class="project-dot" style="background:${escapeHtml(category.color)}"></span>
          <h2>${escapeHtml(category.name)}</h2>
          <span class="project-count">${categoryTasks.length}</span>
        </div>
        <p>${categoryTasks.filter((task) => task.status !== "done").length} open · ${categoryTasks.filter((task) => task.status === "done").length} completed</p>
        <div class="project-task-list">${categoryTasks.slice(0, 3).map((task) =>
          `<div class="project-task"><span class="mini-status mini-${task.status.replace("_", "-")}"></span>${escapeHtml(task.title)}</div>`
        ).join("") || '<div class="muted">No tasks yet</div>'}</div>
        <a class="text-link" href="tasks.html?category=${category.id}">View project ${icons.arrow}</a>
      </article>`;
    }).join("");
  }

  async function start() {
    try {
      if (page === "dashboard") await loadDashboard();
      if (page === "tasks") {
        await populateCategories();
        const initialCategory = new URLSearchParams(window.location.search).get("category");
        if (initialCategory) document.querySelector("#filter-category").value = initialCategory;
        bindTaskForm();
        document.querySelector("#filter-status").addEventListener("change", () => {
          loadTasks().catch((error) => showError(error.message));
        });
        document.querySelector("#filter-category").addEventListener("change", () => {
          loadTasks().catch((error) => showError(error.message));
        });
        document.querySelector("#search-tasks").addEventListener("input", () => {
          window.clearTimeout(window.searchTimer);
          window.searchTimer = window.setTimeout(() => {
            loadTasks().catch((error) => showError(error.message));
          }, 250);
        });
        await loadTasks();
      }
      if (page === "projects") await loadBoard();
    } catch (error) {
      showError(error.message);
    }
  }

  document.querySelectorAll(".current-year").forEach((item) => {
    item.textContent = new Date().getFullYear();
  });
  document.querySelector("#api-status")?.insertAdjacentHTML(
    "beforeend",
    `<span class="api-endpoint">API: ${escapeHtml(TaskAPI.baseUrl)}</span>`,
  );
  start();
})();

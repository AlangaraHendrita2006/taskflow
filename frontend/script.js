const API = "https://taskflow-1-vnjk.onrender.com/api";
let allTasks = [];
let currentFilter = "all";

const taskInput = document.getElementById("taskInput");
const addTaskBtn = document.getElementById("addTaskBtn");
const taskList = document.getElementById("taskList");
const emptyMessage = document.getElementById("emptyMessage");
const totalTasks = document.getElementById("totalTasks");
const pendingTasks = document.getElementById("pendingTasks");
const completedTasks = document.getElementById("completedTasks");
const welcomeUser = document.getElementById("welcomeUser");
const logoutBtn = document.getElementById("logoutBtn");

document.addEventListener("DOMContentLoaded", async () => {
  const loggedIn = await checkLogin();
  if (!loggedIn) return;

  addTaskBtn.addEventListener("click", addTask);
  taskInput.addEventListener("keydown", event => {
    if (event.key === "Enter") addTask();
  });

  document.querySelectorAll(".filter-btn").forEach(button => {
    button.addEventListener("click", () => {
      document.querySelectorAll(".filter-btn").forEach(btn => btn.classList.remove("active"));
      button.classList.add("active");
      currentFilter = button.dataset.filter;
      displayTasks();
    });
  });

  logoutBtn.addEventListener("click", logout);
  await loadTasks();
});

async function checkLogin() {
  try {
    const response = await fetch(`${API}/me`, { credentials: "include" });
    if (!response.ok) {
      window.location.replace("login.html");
      return false;
    }
    const user = await response.json();
    welcomeUser.textContent = `Hi, ${user.username}`;
    return true;
  } catch (error) {
    console.error(error);
    alert("Cannot connect to server. Please start the backend.");
    return false;
  }
}

async function loadTasks() {
  try {
    const response = await fetch(`${API}/tasks`, { credentials: "include" });
    if (response.status === 401) return window.location.replace("login.html");
    if (!response.ok) throw new Error("Could not load tasks");
    allTasks = await response.json();
    updateSummary();
    displayTasks();
  } catch (error) {
    console.error(error);
    alert("Unable to load tasks.");
  }
}

async function addTask() {
  const title = taskInput.value.trim();
  if (!title) return alert("Please enter a task.");
  try {
    const response = await fetch(`${API}/tasks`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title })
    });
    const result = await response.json();
    if (!response.ok) return alert(result.error || "Could not add task");
    taskInput.value = "";
    await loadTasks();
  } catch (error) {
    console.error(error);
    alert("Unable to connect to server.");
  }
}

function updateSummary() {
  const completed = allTasks.filter(task => Number(task.completed) === 1).length;
  totalTasks.textContent = allTasks.length;
  completedTasks.textContent = completed;
  pendingTasks.textContent = allTasks.length - completed;
}

function displayTasks() {
  taskList.innerHTML = "";
  const filtered = allTasks.filter(task => {
    if (currentFilter === "pending") return Number(task.completed) === 0;
    if (currentFilter === "completed") return Number(task.completed) === 1;
    return true;
  });

  emptyMessage.style.display = filtered.length ? "none" : "block";
  emptyMessage.textContent = allTasks.length
    ? "No tasks in this category."
    : "No tasks yet. Add your first task!";

  filtered.forEach(task => {
    const li = document.createElement("li");
    li.className = "task-item";
    if (Number(task.completed) === 1) li.classList.add("completed");

    const title = document.createElement("span");
    title.className = "task-text";
    title.textContent = task.title;

    const actions = document.createElement("div");
    actions.className = "task-actions";

    const completeButton = document.createElement("button");
    completeButton.className = "btn btn-small btn-success";
    completeButton.textContent = Number(task.completed) === 1 ? "Undo" : "Complete";
    completeButton.addEventListener("click", () =>
      updateTask(task.id, Number(task.completed) === 1 ? 0 : 1)
    );

    const deleteButton = document.createElement("button");
    deleteButton.className = "btn btn-small btn-danger";
    deleteButton.textContent = "Delete";
    deleteButton.addEventListener("click", () => deleteTask(task.id));

    actions.append(completeButton, deleteButton);
    li.append(title, actions);
    taskList.appendChild(li);
  });
}

async function updateTask(id, completed) {
  try {
    const response = await fetch(`${API}/tasks/${id}`, {
      method: "PUT",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ completed })
    });
    const result = await response.json();
    if (!response.ok) return alert(result.error || "Could not update task");
    await loadTasks();
  } catch (error) {
    console.error(error);
    alert("Unable to update task.");
  }
}

async function deleteTask(id) {
  if (!confirm("Are you sure you want to delete this task?")) return;
  try {
    const response = await fetch(`${API}/tasks/${id}`, {
      method: "DELETE",
      credentials: "include"
    });
    const result = await response.json();
    if (!response.ok) return alert(result.error || "Could not delete task");
    await loadTasks();
  } catch (error) {
    console.error(error);
    alert("Unable to delete task.");
  }
}

async function logout() {
  try {
    await fetch(`${API}/logout`, {
      method: "POST",
      credentials: "include"
    });
    window.location.replace("login.html");
  } catch (error) {
    console.error(error);
    alert("Logout failed. Please try again.");
  }
}

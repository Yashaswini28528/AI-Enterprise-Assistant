
const API_BASE_URL = "https://ai-enterprise-assistant-1.onrender.com";

function getAuthHeaders() {
  const token = localStorage.getItem("access_token");

  return token
    ? { Authorization: `Bearer ${token}` }
    : {};
}

// Register a new user
export async function registerUser(name, email, password) {
  const response = await fetch(`${API_BASE_URL}/api/auth/register`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ name, email, password }),
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.detail || "Registration failed");
  }

  return data;
}

// Log in an existing user
export async function loginUser(email, password) {
  const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ email, password }),
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.detail || "Login failed");
  }

  localStorage.setItem("access_token", data.access_token);

  return data;
}

// Get the currently logged-in user's profile
export async function getCurrentUser() {
  const response = await fetch(`${API_BASE_URL}/api/auth/me`, {
    headers: getAuthHeaders(),
  });

  if (!response.ok) {
    throw new Error("Failed to fetch user profile");
  }

  return response.json();
}

// Log out
export function logoutUser() {
  localStorage.removeItem("access_token");
}

// Send a message
export async function sendMessage(conversationId, content) {
  const token = localStorage.getItem("access_token");
  const params = new URLSearchParams();

  if (!token) {
    const guestSessionId = localStorage.getItem("guest_session_id");

    if (guestSessionId) {
      params.append("guest_session_id", guestSessionId);
    }
  }

  const queryString = params.toString();
  const url = `${API_BASE_URL}/api/messages${
    queryString ? `?${queryString}` : ""
  }`;

  const response = await fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...getAuthHeaders(),
    },
    body: JSON.stringify({
      conversation_id: conversationId,
      content: content,
      sender: "user",
    }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Failed to send message");
  }

  return response.json();
}
// Get all conversations for an employee
export async function getConversations(employeeId) {
  const token = localStorage.getItem("access_token");

  const guestSessionId = token
    ? null
    : localStorage.getItem("guest_session_id");

  const params = new URLSearchParams({
    employee_id: employeeId,
  });

  if (guestSessionId) {
    params.append("guest_session_id", guestSessionId);
  }

  const response = await fetch(
    `${API_BASE_URL}/api/conversations?${params.toString()}`,
    {
      headers: getAuthHeaders(),
    }
  );

  if (!response.ok) {
    const error = await response.text();
    throw new Error(
      `Failed to fetch conversations (${response.status}): ${error}`
    );
  }

  return response.json();
}

// Create a new conversation
function getGuestSessionId() {
  let sessionId = localStorage.getItem("guest_session_id");

  if (!sessionId) {
    sessionId = crypto.randomUUID();
    localStorage.setItem("guest_session_id", sessionId);
  }

  return sessionId;
}

export async function createConversation(title, employeeId) {
  const token = localStorage.getItem("access_token");

  const response = await fetch(`${API_BASE_URL}/api/conversations`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...getAuthHeaders(),
    },
    body: JSON.stringify({
      title: title,
      employee_id: employeeId,
      guest_session_id: token ? null : getGuestSessionId(),
    }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Failed to create conversation");
  }

  return response.json();
}

// Get messages for a conversation
export async function getConversationMessages(conversationId) {
  const token = localStorage.getItem("access_token");

  const params = new URLSearchParams();

  if (!token) {
    const guestSessionId = localStorage.getItem("guest_session_id");

    if (guestSessionId) {
      params.append("guest_session_id", guestSessionId);
    }
  }

  const queryString = params.toString();
  const url = `${API_BASE_URL}/api/conversations/${conversationId}/messages${
    queryString ? `?${queryString}` : ""
  }`;

  const response = await fetch(url, {
    headers: getAuthHeaders(),
  });

  if (!response.ok) {
    throw new Error("Failed to fetch conversation messages");
  }

  return response.json();
}

// Get all uploaded documents
export async function getDocuments() {
  const response = await fetch(`${API_BASE_URL}/api/documents`, {
  headers: getAuthHeaders(),
});

  if (!response.ok) {
    throw new Error("Failed to fetch documents");
  }

  return response.json();
}
// Get archived documents
export async function getArchivedDocuments() {
  const response = await fetch(`${API_BASE_URL}/api/documents/archived`, {
  headers: getAuthHeaders(),
});

  if (!response.ok) {
    throw new Error("Failed to fetch archived documents");
  }

  return response.json();
}
// Restore an archived document
export async function restoreDocument(documentId) {
  const response = await fetch(
    `${API_BASE_URL}/api/documents/${documentId}/restore`,
    {
      method: "PATCH",
      headers: getAuthHeaders()
    }
  );

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Failed to restore document");
  }

  return response.json();
}
// Archive an uploaded document
export async function archiveDocument(documentId) {
  const response = await fetch(
    `${API_BASE_URL}/api/documents/${documentId}/archive`,
    {
      method: "PATCH",
      headers: getAuthHeaders()
    }
  );

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Failed to archive document");
  }

  return response.json();
}

// Upload a document
export async function uploadDocument(file) {
  const formData = new FormData()
  formData.append("file", file)

  const response = await fetch(
    `${API_BASE_URL}/api/documents/upload`,
    {
      method: "POST",
      headers: getAuthHeaders(),
      body: formData
    }
  )

  if (!response.ok) {
    const error = await response.json()
    throw new Error(error.detail || "Document upload failed")
  }

  return response.json()
}
// Delete an uploaded document
export async function deleteDocument(documentId) {
  const response = await fetch(
    `${API_BASE_URL}/api/documents/${documentId}`,
    {
      method: "DELETE",
      headers: getAuthHeaders(),
    }
  );

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Failed to delete document");
  }

  return response.json();
}
// Delete a conversation
export async function deleteConversation(conversationId, employeeId) {
  const token = localStorage.getItem("access_token");

  const params = new URLSearchParams({
    employee_id: employeeId,
  });

  if (!token) {
    const guestSessionId = localStorage.getItem("guest_session_id");

    if (guestSessionId) {
      params.append("guest_session_id", guestSessionId);
    }
  }

  const response = await fetch(
    `${API_BASE_URL}/api/conversations/${conversationId}?${params.toString()}`,
    {
      method: "DELETE",
      headers: getAuthHeaders(),
    }
  );

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Failed to delete conversation");
  }

  return response.json();
}
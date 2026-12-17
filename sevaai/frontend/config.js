// Environment configuration for SevaAI frontend
// Set window.SEVAAI_API_BASE_URL before loading config.js in production if needed.
const _localHost = window.location.hostname === "127.0.0.1" ? "127.0.0.1" : "localhost";
const CONFIG = {
  API_BASE_URL: window.SEVAAI_API_BASE_URL || `http://${_localHost}:8000/api/v1`
};

window.addEventListener("load", () => {
  document.title = "Local Ollama Chat";

  const settingsButton = document.querySelector('[data-testid="chat-settings"]');
  if (settingsButton) {
    settingsButton.setAttribute("title", "Open model and response settings");
    settingsButton.setAttribute("aria-label", "Open settings");
  }
});

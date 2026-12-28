// Dark is the default. The choice is saved in this browser only.
const KEY = "protege-theme";

export function getTheme() {
  return localStorage.getItem(KEY) === "light" ? "light" : "dark";
}

export function setTheme(theme) {
  localStorage.setItem(KEY, theme);
  const root = document.documentElement;
  root.classList.remove("t-dark", "t-light");
  root.classList.add(theme === "light" ? "t-light" : "t-dark");
}

export function applyStoredTheme() {
  setTheme(getTheme());
}

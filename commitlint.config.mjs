// Commits imported from the Home Assistant integration's repository, from before this
// repository used Conventional Commits.
const imported = [
  "Initial commit: Pod Home integration for Pod Point EV chargers",
  "Make podpoint-mobile-api mypy --strict clean",
  "v0.3.0: ",
  "v0.3.5: ",
  "v0.3.7: ",
  "Release 0.3.9: ",
];

export default {
  extends: ["@commitlint/config-conventional"],
  ignores: [(message) => imported.some((prefix) => message.startsWith(prefix))],
  rules: {
    "header-max-length": [0, "always", Infinity],
    "body-max-line-length": [0, "always", Infinity],
    "footer-max-line-length": [0, "always", Infinity],
  },
};

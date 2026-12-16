import globals from 'globals';

export default [
  { ignores: ['dist/**', 'test-results/**', 'playwright-report/**'] },
  {
    files: ['src/**/*.{js,jsx}', '{e2e,browser-e2e}/**/*.js'],
    languageOptions: { globals: globals.browser, parserOptions: { ecmaFeatures: { jsx: true } } },
    rules: { 'no-undef': 'error', 'no-dupe-keys': 'error', 'no-unreachable': 'error' },
  },
  { files: ['{e2e,browser-e2e}/**/*.js'], languageOptions: { globals: globals.node } },
];

import tseslint from 'typescript-eslint'

export default [
  { ignores: ['dist/**', 'test-results/**', 'playwright-report/**'] },
  ...tseslint.configs.recommended.map(config => ({
    ...config,
    files: ['**/*.{ts,tsx,mts,cts}'],
  })),
  {
    files: ['**/*.{ts,tsx,mts,cts,mjs}'],
    rules: {
      complexity: ['error', 15],
      'no-unreachable': 'error',
      'no-constant-condition': 'error',
      'no-dupe-keys': 'error',
      'no-empty': 'error',
    },
    linterOptions: { reportUnusedDisableDirectives: 'error' },
  },
]

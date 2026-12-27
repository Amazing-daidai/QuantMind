import { defineConfig } from 'vite'

export default defineConfig({
  build: {
    rolldownOptions: {
      onwarn(warning, warn) {
        // 纯客户端构建无需保留 Ant Design 为服务端组件提供的指令。
        if (warning.code === 'MODULE_LEVEL_DIRECTIVE' && warning.message.includes('use client')) return
        warn(warning)
      },
    },
  },
})

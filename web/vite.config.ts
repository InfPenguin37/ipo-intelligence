import { defineConfig } from "vite"
import react from "@vitejs/plugin-react"

export default defineConfig({
  plugins: [react()],
  publicDir: false,
  envDir: false,
  build: { manifest: true, sourcemap: false },
})

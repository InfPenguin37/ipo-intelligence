import {defineConfig} from "@playwright/test"

export default defineConfig({
  testDir:"./tests/browser",
  timeout:60000,
  expect:{timeout:4000},
  workers:1,
  reporter:"list",
  use:{
    actionTimeout:5000,
    browserName:"chromium", timezoneId:"America/Los_Angeles",
    launchOptions:{
      executablePath:process.env.CHROME_PATH ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
      args:["--disable-background-networking","--disable-component-update","--disable-sync",
        "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"],
    },
    serviceWorkers:"block",
    viewport:{width:1440,height:900},
  },
})

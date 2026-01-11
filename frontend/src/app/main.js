import install from "@/packages/install.js"
import logo from "@/packages/assets/logo.png"
import "animate.css";
import 'ant-design-vue/dist/reset.css'; // 🆕 引入 Ant Design Vue 重置样式
import Antd from 'ant-design-vue'; // 🆕 引入 Ant Design Vue 组件库

const files = import.meta.glob('/src/app/views/*/**/*.vue', {eager: true})
const {app, framework, plugins, helpers, pina, middleware} = install()
app.use(Antd) // 🆕 直接在 Vue app 实例上注册 Ant Design Vue
import formCreate from '@form-create/naive-ui'
import naiveUiInstall from '@form-create/naive-ui/auto-import'

formCreate.use(naiveUiInstall)
import * as icons from '@vicons/ionicons5'
import {BehanceOutlined, ReadOutlined, ReconciliationTwotone} from "@vicons/antd"
import {iv, key} from "@/app/config/index.js";
import locaMenus from "@/app/router/menus.js"

const apis = ['/auth/local/register', '/auth/local', '/secretkey', '/bag-menus', '/classify', '/clearCaches', '/upload', '/md5Check'];
framework.use(plugins.useNaivePlugin)
plugins.useApisPlugin.httpConfig = {
    headers: {
        'sing': helpers.encrypt(JSON.stringify({name: 'bag', random: helpers.nanoid()}), iv, key)
    },
}
framework.use(plugins.useApisPlugin, apis)
framework.use(plugins.useIconPlugin, {
    icons: {
        BehanceOutlined,
        ReadOutlined,
        ReconciliationTwotone,
        ...icons
    }
})
framework.use(plugins.useLayoutPlugin)
framework.use(plugins.useLanguagePlugin)
import Console from "@/app/views/agent/Console.vue"

framework.use(plugins.useRouterPlugin, {
    // history: createWebHashHistory(),
    files,
    routes: [
        {
            path: '/home',
            redirect: '/agent/console'
        },
        {
            path: '/test-console',
            component: Console
        }
    ],
    handleMenus: () => {
        console.log("正在加载本地菜单...");
        return Promise.resolve(locaMenus);
    },
})

// 🆕 强制注入 Token 绕过登录（仅供开发调试）
if (!helpers.lscache.get('token')) {
    helpers.lscache.set('token', 'development-token-12345');
}

pina.state.value.global.webSite.title = 'Shadow Clerk Agent'
pina.state.value.global.webSite.footerText = 'Copyright©2024 Vue Bag Admin'
pina.state.value.global.webSite.logo = logo

middleware.eventEmitter.on('API:REQUEST', ({json, text, response}) => {
    const {error} = json || {}
    const details = error?.details || []
    const defaultMessage = response.statusText

    if (text) {
        window.$naive.message.warning(text || defaultMessage)
        return
    }

    if (!error?.details) {
        window.$naive.message.warning(error?.message || defaultMessage)
        return
    }

    if (Reflect.ownKeys(details).length === 0) {
        window.$naive.message.warning(error.message)
    } else {
        details.forEach(item => window.$naive.message.warning(item))
    }
})

middleware.eventEmitter.on("ROUTER:BEFORE", (to, from, next) => {
    next()
})

middleware.eventEmitter.on('APP:LOGOUT', () => {
    $global.helpers.lscache.set('token', null)
    $global.router.push('/login')
})

helpers.browserPatch()
app.use(formCreate)
app.mount("#app")



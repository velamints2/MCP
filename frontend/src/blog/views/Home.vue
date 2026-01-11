<template>
    <section class="section-container py-[220px] bg-[#222]">
        <div class="text-center">
            <h1 class="text-white text-[60px] font-bold wow animate__animated animate__slideInDown">
                影子员工 - 个人生产力智能管家</h1>
            <p class="text-gray-400 text-xl mt-4">已连接至后端 MCP 智能体引擎</p>
        </div>
        <div class="action">
            <n-grid cols="12" item-responsive responsive="screen">
                <n-grid-item class="text-center mt-10" span="12 m:4 l:4" offset="0 m:4 l:4">
                    <n-button class="wow animate__animated animate__pulse animate__infinite" @click="handleSkip({url: '/agent/console'})"
                              size="large" type="primary" strong>
                        进入影子员工控制台
                    </n-button>
                </n-grid-item>
            </n-grid>
        </div>
    </section>
</template>
<script setup>
const compData = reactive({
    btns: [
        {
            url: '/admin',
            title: '在线演示',
            type: 'success',
            className: 'animate__slideInLeft'
        },
        {
            url: '/doc/index.html',
            title: '查看文档',
            type: "warning",
            className: 'animate__slideInLeft'
        },
        {
            url: '',
            title: '查看客户端',
            type: 'info',
            className: 'animate__slideInRight'
        },
        {
            title: '下载源码',
            type: "error",
            url: 'https://github.com/hangjob/vue-bag-admin',
            className: 'animate__slideInRight'
        }
    ]
})
const handleSkip = (item) => {
    if (item.url) {
        window.open(item.url, item.url)
    } else {
        $global.naive.notification.info({
            title: '敬请期待',
            content: '正在使用Tauri2.0构建体积更小更安全的客户端，敬请期待',
            duration: 3000
        })
    }
}

</script>

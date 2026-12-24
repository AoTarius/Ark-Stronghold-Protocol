import { computed, nextTick, onBeforeUnmount, ref, shallowRef } from 'vue'

type PictureInPicture = {
  requestWindow(options: { width: number; height: number; preferInitialWindowPlacement: boolean }): Promise<Window>
}

export function useStageWindow() {
  const api = (window as Window & { documentPictureInPicture?: PictureInPicture }).documentPictureInPicture
  const pip = shallowRef<Window>()
  const lock = ref<HTMLDialogElement>()
  const opening = ref(false)
  const message = ref('')
  const expanded = ref(false)
  const compact = ref(false)
  const moving = ref(false)
  const toggleButton = ref<HTMLButtonElement>()
  let motion: Animation | undefined
  const panel = ref<HTMLElement>()
  let disposed = false
  const sizes = [6, 8, 10] as const
  const columns = ref<typeof sizes[number]>(6)
  const cardWidth = 70
  const gap = 8
  const padding = 12
  const width = computed(() => 2 * padding + columns.value * cardWidth + (columns.value - 1) * gap)
  const panelStyle = computed(() => ({
    width: width.value + 'px',
    padding: padding + 'px',
  }))
  const lineupStyle = computed(() => ({
    gridTemplateColumns: 'repeat(' + columns.value + ', ' + cardWidth + 'px)',
    gap: gap + 'px',
  }))

  // 先按选定宽度排版，再一次性调整宽高，展开的运营文字也按新宽度测量。
  async function fitWindow() {
    if (!pip.value || compact.value) return
    await nextTick()
    const child = pip.value
    if (!child || child.closed || !panel.value) return
    child.scrollTo(0, 0)
    const height = Math.min(panel.value.offsetHeight, Math.round(child.screen.availHeight * 0.65))
    const dx = width.value - child.innerWidth
    const dy = height - child.innerHeight
    if (dx || dy) {
      try { child.resizeBy(dx, dy) } catch { /* 浏览器限制窗口尺寸时仍可滚动 */ }
    }
  }

  // 外框由浏览器管理，每次点击只请求一次缩放。内容动画在小窗内运行。
  async function toggleCompact() {
    const child = pip.value
    const content = panel.value
    if (!child || !content || moving.value) return
    moving.value = true
    const folding = !compact.value
    try {
      child.scrollTo(0, 0)
      if (!folding) {
        compact.value = false
        await fitWindow()
      }
      if (pip.value !== child) return
      if (!child.matchMedia('(prefers-reduced-motion: reduce)').matches) {
        motion = content.animate([
          { opacity: 1, transform: 'scale(1)' },
          { opacity: 0, transform: 'scale(0.12)' }
        ], {
          duration: 210, direction: folding ? 'normal' : 'reverse',
          easing: folding ? 'cubic-bezier(.55,0,.85,.45)' : 'cubic-bezier(.15,.55,.45,1)'
        })
        await motion.finished.catch(() => {})
      }
      if (pip.value !== child) return
      if (folding) {
        compact.value = true
        await nextTick()
        // 请求最小内容区，浏览器会按平台下限调整。
        try { child.resizeBy(48 - child.innerWidth, 48 - child.innerHeight) } catch { /* 保留展开按钮 */ }
      }
      toggleButton.value?.focus({ preventScroll: true })
    } finally {
      if (pip.value === child) {
        motion = undefined
        moving.value = false
      }
    }
  }

  function setColumns(value: typeof sizes[number]) {
    columns.value = value
    fitWindow()
  }

  function close() {
    const child = pip.value
    motion?.cancel()
    motion = undefined
    moving.value = false
    compact.value = false
    pip.value = undefined
    expanded.value = false
    lock.value?.close()
    window.removeEventListener('pagehide', close)
    if (child) {
      child.removeEventListener('pagehide', close)
      if (!child.closed) child.close()
    }
  }

  async function open(title: string, count: number) {
    if (opening.value || pip.value) return
    if (!window.isSecureContext || !api) {
      message.value = !window.isSecureContext
        ? '悬浮窗需要安全连接，请通过 HTTPS 或 localhost 打开本站。'
        : '当前浏览器不支持文档画中画，请用新版桌面 Chrome 或 Edge 打开。'
      return
    }
    opening.value = true
    message.value = ''
    try {
      // 108px 阶段栏、标题和上下留白，每行 70px 头像、4px 间距、16px 名称。
      const rows = Math.max(1, Math.ceil(count / columns.value))
      const child = await api.requestWindow({
        width: width.value, height: 108 + rows * 90 + (rows - 1) * gap,
        preferInitialWindowPlacement: true
      })
      if (disposed || child.closed) {
        child.close()
        return
      }
      pip.value = child
      child.addEventListener('pagehide', close)
      window.addEventListener('pagehide', close)
      const doc = child.document
      doc.title = title
      doc.documentElement.lang = document.documentElement.lang
      doc.documentElement.dataset.theme = document.documentElement.dataset.theme
      // Vite 开发环境使用内联样式，生产环境使用外部样式表。
      for (const style of document.querySelectorAll('style, link[rel="stylesheet"]')) {
        doc.head.append(style.cloneNode(true))
      }
      lock.value?.showModal()
    } catch {
      close()
      message.value = '无法打开悬浮窗，请检查浏览器的画中画权限后重试。'
    } finally {
      opening.value = false
    }
  }

  onBeforeUnmount(() => {
    disposed = true
    close()
  })
  return { pip, lock, opening, message, expanded, open, close, panel, fitWindow,
    sizes, columns, setColumns, panelStyle, lineupStyle, compact, moving, toggleCompact, toggleButton }
}

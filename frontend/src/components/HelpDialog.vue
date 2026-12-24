<script setup lang="ts">
import { ref } from 'vue'
import { CircleHelp, X } from 'lucide-vue-next'

const dialog = ref<HTMLDialogElement>()
</script>

<template>
  <button aria-label="使用说明" title="使用说明" aria-haspopup="dialog" @click="dialog?.showModal()">
    <CircleHelp/><span>使用说明</span>
  </button>
  <Teleport to="body">
    <dialog ref="dialog" aria-labelledby="help-title">
      <div class="heading">
        <h2 id="help-title">使用说明</h2>
        <button class="reset" aria-label="关闭" @click="dialog?.close()"><X/></button>
      </div>
      <h3>1　选择当局 Ban 位</h3>
      <p>手机上先点「选择」展开列表。点击盟约进行禁用，再次点击可取消。干员的核心盟约全部被禁时才会出局，没有核心盟约时则看全部附加盟约。被禁干员会在所属的每个已禁盟约下按等阶从高到低展示，总人数只计一次。</p>
      <h3>2　标记玩法偏好</h3>
      <p>展开「玩法偏好」，先选「想玩」或「不想玩」，再点击核心盟约或策略。再次点击同一选项即可取消。偏好只调整顺序。</p>
      <h3>3　查看推荐</h3>
      <p>系统自动排除缺少必需盟约或干员的玩法。推荐盟约被 Ban 时，玩法仍会显示，卡片下方会标出受影响的盟约。点击玩法卡片进入详情，切换阶段查看对应阵容和运营说明。返回列表会保留当局选择。</p>
      <h3>4　图鉴</h3>
      <p>在顶部切换到图鉴，按职业、等阶和盟约查找干员。点击卡片可对照普通和精锐特质，查看盟约效果和关联玩法。外援单独列出，不参与当前 Ban 判定。装备可按等阶查看基础和进阶效果，策略可查看指令与解锁条件，盟约详情列出全部所属干员。</p>
    </dialog>
  </Teleport>
</template>

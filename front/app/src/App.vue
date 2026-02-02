<template>
  <div class="wrap">
    <header class="header">
      <h1 class="title">🎭 LLM 虚拟角色聊天</h1>
      <p class="subtitle">与AI角色进行沉浸式对话体验</p>
    </header>

    <section class="panel">
      <div class="row">
        <div class="select-group">
          <label class="label">选择角色：</label>
          <div class="select-wrapper">
            <select v-model.number="selectedCharacterId" class="select">
              <option :value="0">-- 请选择角色 --</option>
              <option v-for="c in characters" :key="c.id" :value="c.id">
                {{ c.name }}
              </option>
            </select>
            <div class="select-arrow">▼</div>
          </div>
        </div>
        
        <button 
          @click="loadCharacters" 
          :disabled="loadingChars"
          class="refresh-btn"
        >
          <span v-if="loadingChars">⌛</span>
          <span v-else>🔄 刷新角色</span>
        </button>
      </div>

      <transition name="fade">
        <div v-if="selectedCharacter" class="role-card">
          <div class="role-avatar">👤</div>
          <div class="role-info">
            <div class="role-name">{{ selectedCharacter.name }}</div>
            <div class="role-bio">{{ selectedCharacter.bio }}</div>
          </div>
        </div>
      </transition>
    </section>

    <section class="chat-container">
      <div class="messages" ref="msgBox">
        <div v-if="messages.length === 0" class="empty-state">
          <div class="empty-icon">💬</div>
          <p>选择角色开始对话</p>
          <p class="empty-hint">消息将在这里显示</p>
        </div>
        
        <!-- AI消息 - 左侧 -->
        <div v-for="(m, idx) in messages" :key="idx">
          <div v-if="m.role === 'assistant'" class="ai-message">
            <div class="bubble ai-bubble">
              <div class="meta">
                <span class="role-icon">🤖</span>
                {{ selectedCharacter?.name || "AI" }}
                <span class="time">{{ formatTime(m.created_at) }}</span>
              </div>
              <div class="text">{{ m.text }}</div>
            </div>
          </div>
          
          <!-- 用户消息 - 右侧 -->
          <div v-else-if="m.role === 'user'" class="user-message">
            <div class="bubble user-bubble">
              <div class="meta">
                <span class="role-icon">👤</span>
                我
                <span class="time">{{ formatTime(m.created_at) }}</span>
              </div>
              <div class="text">{{ m.text }}</div>
            </div>
          </div>
        </div>
        
        <div v-if="sending" class="typing-indicator">
          <div class="dot"></div>
          <div class="dot"></div>
          <div class="dot"></div>
          <span class="typing-text">{{ selectedCharacter?.name || 'AI' }} 正在输入...</span>
        </div>
      </div>

      <div class="composer">
        <div class="input-wrapper">
          <input 
            v-model="inputText" 
            placeholder="输入消息..." 
            @keydown.enter="send"
            :disabled="sending || !selectedCharacter"
            class="message-input"
          />
          <div class="input-hint" v-if="!selectedCharacter">
            ⚠️ 请先选择角色
          </div>
        </div>
        <button 
          @click="send" 
          :disabled="sending || !canSend"
          class="send-btn"
          :class="{ disabled: !canSend }"
        >
          <span v-if="sending">⏳</span>
          <span v-else>📤 发送</span>
        </button>
      </div>

      <div class="footer-hint">
        <span>🛠️ 后端接口：/api/characters/ & /api/chat/</span>
        <span v-if="sessionId" class="session-id">会话ID: {{ sessionId.slice(0, 8) }}...</span>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch, computed, nextTick } from "vue"
import {
  apiGet,
  apiPost,
  loadSessionId,
  saveSessionId,
  type Character,
  type ChatMessage,
} from "./api"

const characters = ref<Character[]>([])
const selectedCharacterId = ref<number>(0)

const selectedCharacter = computed(() => {
  return characters.value.find(c => c.id === selectedCharacterId.value) || null
})

const loadingChars = ref(false)
const sending = ref(false)

const sessionId = ref<string | null>(null)
const messages = ref<ChatMessage[]>([])
const inputText = ref("")

const canSend = computed(() => {
  return selectedCharacterId.value > 0 && inputText.value.trim().length > 0 && !sending.value
})

const msgBox = ref<HTMLElement | null>(null)
async function scrollToBottom() {
  await nextTick()
  msgBox.value?.scrollTo({ top: msgBox.value.scrollHeight, behavior: "smooth" })
}

function formatTime(isoString: string) {
  const date = new Date(isoString)
  return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

async function loadCharacters() {
  loadingChars.value = true
  try {
    characters.value = await apiGet<Character[]>("/api/characters/")
    // 可选：默认选第一个
    if (characters.value.length > 0 && selectedCharacterId.value === 0) {
      selectedCharacterId.value = characters.value[0].id
    }
  } finally {
    loadingChars.value = false
  }
}

async function send() {
  if (!canSend.value) return

  const text = inputText.value.trim()
  inputText.value = ""

  // 本地先显示 user
  messages.value.push({
    id: Date.now(),
    role: "user",
    text,
    created_at: new Date().toISOString(),
  })
  await scrollToBottom()

  // 组 payload
  const payload: any = {
    character_id: selectedCharacterId.value,
    text,
  }
  if (sessionId.value) payload.session_id = sessionId.value

  sending.value = true
  try {
    const resp = await apiPost<{
      session_id: string
      character_id: number
      assistant_text: string
    }>("/api/chat/", payload)

    sessionId.value = resp.session_id
    saveSessionId(selectedCharacterId.value, resp.session_id)

    messages.value.push({
      id: Date.now() + 1,
      role: "assistant",
      text: resp.assistant_text,
      created_at: new Date().toISOString(),
    })
    await scrollToBottom()
  } finally {
    sending.value = false
  }
}

watch(selectedCharacterId, (id) => {
  if (!id) {
    sessionId.value = null
    messages.value = []
    return
  }
  sessionId.value = loadSessionId(id)
  messages.value = [] // MVP：先不拉历史（你后端也没实现 sessions API）
})

onMounted(async () => {
  await loadCharacters()
})
</script>
<style>
html, body {
  margin: 0;
  padding: 0;
  width: 100%;
  height: 100%;
  /* 统一背景色，防止出现白边 */
  background-color: #f5f7fa; 
}

#app {
  /* Vue 的根节点也需要撑满，否则内容居中可能会有问题 */
  width: 100%;
  min-height: 100%;
  display: flex;
  justify-content: center; /* 水平居中 */
  padding-top: 20px;       /* 顶部留白 */
  padding-bottom: 20px;    /* 底部留白 */
  box-sizing: border-box;
}
</style>

<style scoped>
.wrap {
  width: 100%;
  max-width: 800px;
  /* 不需要 margin: 0 auto，因为父级 #app 已经负责居中了 */
  /* 也不需要 min-height: 100vh，让内容自然撑开即可 */
  background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
  border-radius: 16px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
  display: flex;
  flex-direction: column;
}

/* --- 下面是你原有的样式，保持不变 --- */

.header {
  text-align: center;
  margin-bottom: 30px;
  padding: 20px;
  background: white;
  border-radius: 16px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
}

.title {
  margin: 0;
  color: #2c3e50;
  font-size: 28px;
  font-weight: 700;
}

.subtitle {
  margin: 8px 0 0;
  color: #7f8c8d;
  font-size: 14px;
}

.panel {
  background: white;
  border-radius: 16px;
  padding: 24px;
  margin-bottom: 24px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.2);
}

.row {
  display: flex;
  gap: 16px;
  align-items: center;
  flex-wrap: wrap;
  margin-bottom: 20px;
}

.select-group {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
  min-width: 300px;
}

.label {
  font-weight: 600;
  color: #2c3e50;
  white-space: nowrap;
}

.select-wrapper {
  position: relative;
  flex: 1;
}

.select {
  width: 100%;
  padding: 12px 40px 12px 16px;
  border: 2px solid #e0e6ed;
  border-radius: 12px;
  background: white;
  font-size: 14px;
  color: #333;
  cursor: pointer;
  appearance: none;
  transition: all 0.3s ease;
}

.select:hover {
  border-color: #3498db;
}

.select:focus {
  outline: none;
  border-color: #2980b9;
  box-shadow: 0 0 0 3px rgba(52, 152, 219, 0.1);
}

.select-arrow {
  position: absolute;
  right: 16px;
  top: 50%;
  transform: translateY(-50%);
  color: #7f8c8d;
  pointer-events: none;
}

.refresh-btn {
  padding: 12px 24px;
  border-radius: 12px;
  border: none;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
  white-space: nowrap;
}

.refresh-btn:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
}

.refresh-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.role-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
  border-radius: 12px;
  border-left: 4px solid #3498db;
  animation: fadeIn 0.5s ease;
}

.role-avatar {
  font-size: 32px;
  flex-shrink: 0;
}

.role-info {
  flex: 1;
}

.role-name {
  font-size: 18px;
  font-weight: 700;
  color: #2c3e50;
  margin-bottom: 4px;
}

.role-bio {
  color: #5a6c7d;
  font-size: 14px;
  line-height: 1.5;
}

.chat-container {
  background: white;
  border-radius: 16px;
  overflow: hidden;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.12);
  border: 1px solid rgba(255, 255, 255, 0.2);
}

.messages {
  height: 500px;
  overflow-y: auto;
  padding: 24px;
  background: linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%);
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #94a3b8;
  text-align: center;
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
  opacity: 0.5;
}

.empty-hint {
  font-size: 14px;
  margin-top: 8px;
  opacity: 0.7;
}

.ai-message {
  display: flex;
  justify-content: flex-start;
  animation: slideInLeft 0.3s ease;
}

.user-message {
  display: flex;
  justify-content: flex-end;
  animation: slideInRight 0.3s ease;
}

.bubble {
  max-width: 70%;
  border-radius: 18px;
  padding: 16px 20px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  word-break: break-word;
  overflow-wrap: break-word;
}

.ai-bubble {
  background: white;
  color: #2c3e50;
  border: 1px solid #e2e8f0;
  border-bottom-left-radius: 4px;
}

.user-bubble {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-bottom-right-radius: 4px;
}

.meta {
  font-size: 12px;
  opacity: 0.9;
  margin-bottom: 8px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.role-icon {
  font-size: 14px;
}

.time {
  margin-left: auto;
  font-size: 11px;
  opacity: 0.7;
}

.text {
  line-height: 1.6;
  font-size: 15px;
  white-space: pre-wrap;
  word-break: break-word;
}

.typing-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 16px;
  background: white;
  border-radius: 12px;
  border: 1px solid #e2e8f0;
  width: fit-content;
  margin-top: 10px;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #3498db;
  animation: bounce 1.4s infinite ease-in-out;
}

.dot:nth-child(2) { animation-delay: -0.32s; }
.dot:nth-child(3) { animation-delay: -0.16s; }

.typing-text {
  font-size: 13px;
  color: #64748b;
  margin-left: 8px;
}

.composer {
  display: flex;
  gap: 12px;
  padding: 20px;
  background: #f8fafc;
  border-top: 1px solid #e2e8f0;
}

.input-wrapper {
  flex: 1;
  position: relative;
}

.message-input {
  width: 100%;
  padding: 16px 20px;
  border: 2px solid #e2e8f0;
  border-radius: 12px;
  font-size: 15px;
  transition: all 0.3s ease;
  background: white;
}

.message-input:focus {
  outline: none;
  border-color: #3498db;
  box-shadow: 0 0 0 3px rgba(52, 152, 219, 0.1);
}

.message-input:disabled {
  background: #f1f5f9;
  cursor: not-allowed;
}

.input-hint {
  position: absolute;
  right: 12px;
  top: 50%;
  transform: translateY(-50%);
  font-size: 12px;
  color: #e74c3c;
  background: rgba(231, 76, 60, 0.1);
  padding: 4px 8px;
  border-radius: 6px;
}

.send-btn {
  padding: 16px 32px;
  border-radius: 12px;
  border: none;
  background: linear-gradient(135deg, #3498db 0%, #2980b9 100%);
  color: white;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
  white-space: nowrap;
  min-width: 120px;
}

.send-btn:hover:not(.disabled) {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(52, 152, 219, 0.4);
}

.send-btn.disabled {
  background: #cbd5e1;
  cursor: not-allowed;
  opacity: 0.7;
}

.footer-hint {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 20px;
  background: #f1f5f9;
  border-top: 1px solid #e2e8f0;
  font-size: 12px;
  color: #64748b;
}

.session-id {
  font-family: monospace;
  background: rgba(0, 0, 0, 0.05);
  padding: 4px 8px;
  border-radius: 4px;
}

/* 动画 */
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(-10px); }
  to { opacity: 1; transform: translateY(0); }
}

@keyframes slideInLeft {
  from { opacity: 0; transform: translateX(-20px); }
  to { opacity: 1; transform: translateX(0); }
}

@keyframes slideInRight {
  from { opacity: 0; transform: translateX(20px); }
  to { opacity: 1; transform: translateX(0); }
}

@keyframes bounce {
  0%, 80%, 100% { transform: scale(0); }
  40% { transform: scale(1.0); }
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease, transform 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}

/* 滚动条美化 */
.messages::-webkit-scrollbar {
  width: 6px;
}

.messages::-webkit-scrollbar-track {
  background: #f1f5f9;
  border-radius: 3px;
}

.messages::-webkit-scrollbar-thumb {
  background: #cbd5e1;
  border-radius: 3px;
}

.messages::-webkit-scrollbar-thumb:hover {
  background: #94a3b8;
}
</style>
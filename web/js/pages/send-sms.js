/**
 * SMS Cat Web - 发送短信页面
 */
(function() {
  'use strict';

  async function render(container) {
    container.innerHTML = `
      <div class="max-w-3xl mx-auto">
        <!-- 头部 -->
        <div class="bg-white rounded-xl shadow-[0_2px_8px_rgba(0,0,0,0.06)] border border-slate-200 overflow-hidden mb-6">
          <div class="p-6 border-b border-slate-100 bg-slate-50/50">
            <h2 class="font-h2 text-slate-900">发送短信</h2>
            <p class="font-body-sm text-slate-500 mt-1">编写消息并发送到指定手机号，支持中文（单条上限70字）</p>
          </div>
          
          <div class="p-6 lg:p-8 space-y-7">
            <!-- 手机号 -->
            <div class="space-y-2">
              <label class="font-label text-slate-700 flex items-center gap-2" for="send-phone">
                <span class="material-symbols-outlined text-base">call</span> 收件人手机号
              </label>
              <div class="relative">
                <div class="absolute inset-y-0 left-0 flex items-center pl-4 pr-3 pointer-events-none text-slate-400 border-r border-slate-200 rounded-l-lg bg-slate-50">
                  <span class="text-sm font-semibold">+86</span>
                </div>
                <input type="tel" id="send-phone" placeholder="输入手机号，如 13800138000" 
                  class="w-full pl-16 pr-4 py-3.5 rounded-lg border border-slate-200 bg-white focus:ring-2 focus:ring-primary focus:border-primary transition-all font-body text-base"
                  autocomplete="off"/>
              </div>
              <p class="text-[11px] text-slate-400 px-1">支持中国大陆手机号，无需加 +86 前缀</p>
            </div>

            <!-- 消息内容 -->
            <div class="space-y-2">
              <div class="flex items-center justify-between">
                <label class="font-label text-slate-700 flex items-center gap-2" for="send-content">
                  <span class="material-symbols-outlined text-base">sms</span> 短信内容
                </label>
                <span id="send-char-count" class="text-[11px] font-bold px-2.5 py-0.5 rounded bg-blue-50 text-primary">0 / 70 字</span>
              </div>
              <textarea id="send-content" rows="5" placeholder="在此输入短信内容...&#10;&#10;支持中英文混合，中文按70字/条计算"
                class="w-full p-4 rounded-lg border border-slate-200 bg-white focus:ring-2 focus:ring-primary focus:border-primary transition-all font-body resize-none leading-relaxed"></textarea>
              
              <!-- 元数据面板 -->
              <div class="grid grid-cols-4 gap-3 mt-3">
                <div class="bg-slate-50 p-3 rounded-lg border border-slate-100">
                  <span class="block text-[10px] uppercase tracking-wider text-slate-400 font-bold mb-1">编码</span>
                  <span id="send-meta-encoding" class="font-label-sm text-slate-700">UCS-2 BE</span>
                </div>
                <div class="bg-slate-50 p-3 rounded-lg border border-slate-100">
                  <span class="block text-[10px] uppercase tracking-wider text-slate-400 font-bold mb-1">分段数</span>
                  <span id="send-meta-segments" class="font-label-sm text-slate-700">1 条</span>
                </div>
                <div class="bg-slate-50 p-3 rounded-lg border border-slate-100">
                  <span class="block text-[10px] uppercase tracking-wider text-slate-400 font-bold mb-1">字节数</span>
                  <span id="send-meta-bytes" class="font-label-sm text-slate-700">0 B</span>
                </div>
                <div class="bg-slate-50 p-3 rounded-lg border border-slate-100">
                  <span class="block text-[10px] uppercase tracking-wider text-slate-400 font-bold mb-1">状态</span>
                  <span id="send-meta-status" class="font-label-sm text-secondary">就绪</span>
                </div>
              </div>
            </div>

            <!-- 操作按钮 -->
            <div class="flex items-center justify-end gap-3 pt-5 border-t border-slate-100">
              <button id="btn-clear" onclick="SendPage.clearForm()" class="px-6 py-2.5 rounded-lg font-label text-slate-600 hover:bg-slate-100 transition-colors active:scale-[0.98]">清空</button>
              <button id="btn-send" onclick="SendPage.sendSms()" class="px-8 py-2.5 rounded-lg bg-primary text-white font-label shadow-md shadow-primary/20 hover:bg-primary-container active:scale-[0.98] transition-all flex items-center gap-2">
                <span class="material-symbols-outlined text-sm">send</span> 发送
              </button>
            </div>
          </div>
        </div>

        <!-- 模板快捷区 -->
        <div class="bg-white rounded-xl shadow-[0_2px_8px_rgba(0,0,0,0.06)] border border-slate-200 p-6">
          <div class="flex items-center gap-2 mb-3">
            <span class="material-symbols-outlined text-secondary">auto_awesome</span>
            <h3 class="font-h3">快速模板</h3>
          </div>
          <p class="font-body text-sm text-slate-500 mb-3">点击模板自动填充内容</p>
          <div class="flex flex-wrap gap-2" id="template-tags"></div>
        </div>
      </div>
    `;

    // 绑定事件和渲染模板（render是独立函数不是SendPage的方法，用SendPage.xxx调用）
    SendPage.bindEvents();
    SendPage.renderTemplates();
  }

  const templates = [
    { name: '问候语', content: '你好！祝你今天工作顺利，生活愉快！' },
    { name: '验证码', content: '【SMS Cat】您的验证码是 %CODE%，5分钟内有效。请勿泄露给他人。' },
    { name: '天气提醒', content: '今天天气晴朗，气温适宜。出门记得带把伞以防万一哦！祝你一天好心情~' },
    { name: '会议通知', content: '【通知】请于今天下午14:00在会议室参加项目讨论会，请准时参加，收到请回复。' },
  ];

  const SendPage = {
    bindEvents() {
      const input = document.getElementById('send-content');
      if (input) {
        input.addEventListener('input', Utils.debounce(() => this.updateCharCount(), 150));
      }
    },

    renderTemplates() {
      const container = document.getElementById('template-tags');
      if (!container) return;
      container.innerHTML = templates.map(t => `
        <button onclick='SendPage.fillTemplate(${JSON.stringify(t.content).replace(/'/g, "&#39;")})'
          class="px-3 py-1.5 bg-surface-container rounded-full text-xs font-medium text-slate-600 hover:bg-primary hover:text-white hover:border-primary border border-slate-200 transition-all cursor-pointer">
          ${Utils.escapeHtml(t.name)}
        </button>`).join('');
    },

    fillTemplate(content) {
      const el = document.getElementById('send-content');
      if (el) { el.value = content; this.updateCharCount(); }
    },

    updateCharCount() {
      const el = document.getElementById('send-content');
      if (!el) return;
      
      const stats = Utils.smsStats(el.value);
      const countEl = document.getElementById('send-char-count');
      const encEl = document.getElementById('send-meta-encoding');
      const segEl = document.getElementById('send-meta-segments');
      const bytesEl = document.getElementById('send-meta-bytes');
      const statusEl = document.getElementById('send-meta-status');
      
      if (countEl) {
        countEl.textContent = `${stats.totalChars} / ${stats.limit} 字`;
        if (stats.totalChars > stats.limit) {
          countEl.className = 'text-[11px] font-bold px-2.5 py-0.5 rounded bg-error-container text-error';
        } else if (stats.totalChars > stats.limit * 0.9) {
          countEl.className = 'text-[11px] font-bold px-2.5 py-0.5 rounded bg-yellow-50 text-yellow-700';
        } else {
          countEl.className = 'text-[11px] font-bold px-2.5 py-0.5 rounded bg-blue-50 text-primary';
        }
      }
      if (encEl) encEl.textContent = stats.hasChinese ? 'UCS-2 BE' : 'GSM';
      if (segEl) segEl.textContent = `${stats.segments} 条`;
      if (bytesEl) bytesEl.textContent = `${stats.totalBytes} B`;
      if (statusEl) {
        statusEl.textContent = stats.totalChars > stats.limit ? '超长' : stats.totalChars > stats.limit * 0.9 ? '接近上限' : '就绪';
        statusEl.className = 'font-label-sm ' + (
          stats.totalChars > stats.limit ? 'text-error' : 
          stats.totalChars > stats.limit * 0.9 ? 'text-yellow-600' : 'text-secondary');
      }
    },

    clearForm() {
      document.getElementById('send-phone').value = '';
      document.getElementById('send-content').value = '';
      this.updateCharCount();
    },

    async sendSms() {
      const phoneInput = document.getElementById('send-phone');
      const contentInput = document.getElementById('send-content');
      const btn = document.getElementById('btn-send');

      const phone = (phoneInput.value || '').trim().replace(/\D/g, '');
      const content = (contentInput.value || '').trim();

      // 校验
      if (!phone) {
        App.warn('请输入手机号'); phoneInput.focus(); return;
      }
      if (!/^1\d{10}$/.test(phone)) {
        App.error('手机号格式不正确（需11位数字，1开头）'); phoneInput.focus(); return;
      }
      if (!content) {
        App.warn('请输入短信内容'); contentInput.focus(); return;
      }

      const stats = Utils.smsStats(content);
      if (stats.totalChars > stats.limit) {
        App.confirm('内容超长', `当前${stats.totalChars}字超过${stats.limit}字限制。\n是否仍尝试发送？（可能失败）`, () => {
          this.doSend(phone, content, btn);
        });
        return;
      }

      this.doSend(phone, content, btn);
    },

    async doSend(phone, content, btn) {
      // Loading态
      btn.disabled = true;
      btn.innerHTML = '<span class="spinner mr-2"></span>发送中...';

      try {
        const result = await Api.sendSms(phone, content);
        App.success(`发送成功! CMGS: ${result.data?.message_id || result.data?.ref || 'OK'}`);
        // 清空表单
        this.clearForm();
      } catch (e) {
        App.error('发送失败: ' + e.message);
      } finally {
        btn.disabled = false;
        btn.innerHTML = '<span class="material-symbols-outlined text-sm">send</span> 发送';
      }
    },
  };

  window.SendPage = SendPage;
  App.registerPage('send', render);
})();

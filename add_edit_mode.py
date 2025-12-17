#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
添加编辑模式，避免按键选择与测试输入冲突
"""

# 读取现有文件
with open('settings.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. 在"当前触发键显示"后添加"编辑"按钮
old_display_section = '''                <!-- 当前选择显示 -->
                <div class="mb-6 p-4 bg-indigo-50 rounded-lg">
                    <p class="text-sm text-gray-600 mb-2">当前触发键：</p>
                    <p id="current-hotkey-display" class="text-2xl font-bold text-indigo-600">加载中...</p>
                </div>'''

new_display_section = '''                <!-- 当前选择显示 -->
                <div class="mb-6 p-4 bg-indigo-50 rounded-lg">
                    <div class="flex items-center justify-between mb-2">
                        <p class="text-sm text-gray-600">当前触发键：</p>
                        <button id="edit-hotkey-btn" class="px-3 py-1 text-sm bg-indigo-600 text-white rounded hover:bg-indigo-700 transition-colors">
                            编辑
                        </button>
                    </div>
                    <p id="current-hotkey-display" class="text-2xl font-bold text-indigo-600">加载中...</p>
                </div>'''

content = content.replace(old_display_section, new_display_section)

# 2. 修改提示信息
old_hint = '''                <!-- 提示信息 -->
                <div class="mt-6 p-4 bg-blue-50 rounded-lg">
                    <p class="text-sm text-blue-800">
                        💡 <strong>使用方法：</strong><br>
                        • 单击选择单个键<br>
                        • 同时按下两个键选择组合键<br>
                        • 按键会高亮显示您的选择
                    </p>
                </div>'''

new_hint = '''                <!-- 提示信息 -->
                <div class="mt-6 p-4 bg-blue-50 rounded-lg">
                    <p class="text-sm text-blue-800">
                        💡 <strong>使用方法：</strong><br>
                        • 点击"编辑"按钮进入编辑模式<br>
                        • 使用键盘或鼠标选择触发键<br>
                        • 点击"保存"完成设置
                    </p>
                </div>'''

content = content.replace(old_hint, new_hint)

# 3. 在JavaScript中添加编辑模式状态和逻辑
old_global_state = '''        // 全局状态
        let selectedKeys = new Set();  // 已选择的键（持久状态）
        let currentHotkey = '';
        let pressedKeys = new Set();   // 当前按下的键（临时状态，用于视觉反馈）'''

new_global_state = '''        // 全局状态
        let selectedKeys = new Set();  // 已选择的键（持久状态）
        let currentHotkey = '';
        let pressedKeys = new Set();   // 当前按下的键（临时状态，用于视觉反馈）
        let isEditingHotkey = false;   // 是否处于编辑模式'''

content = content.replace(old_global_state, new_global_state)

# 4. 修改键盘监听，只在编辑模式下生效
old_keydown = '''        // 处理按键按下
        function handleKeyDown(event) {
            const key = identifyKey(event);
            if (!key) return;

            event.preventDefault();'''

new_keydown = '''        // 处理按键按下
        function handleKeyDown(event) {
            // 只在编辑模式下处理按键
            if (!isEditingHotkey) return;
            
            const key = identifyKey(event);
            if (!key) return;

            event.preventDefault();'''

content = content.replace(old_keydown, new_keydown)

old_keyup = '''        // 处理按键释放
        function handleKeyUp(event) {
            const key = identifyKey(event);
            if (!key) return;'''

new_keyup = '''        // 处理按键释放
        function handleKeyUp(event) {
            // 只在编辑模式下处理按键
            if (!isEditingHotkey) return;
            
            const key = identifyKey(event);
            if (!key) return;'''

content = content.replace(old_keyup, new_keyup)

# 5. 在initButtonListeners中添加编辑按钮逻辑
old_init_buttons = '''        // 初始化按钮监听
        function initButtonListeners() {
            // 按键按钮点击 - 与键盘行为一致
            Object.entries(keyMap).forEach(([key, id]) => {'''

new_init_buttons = '''        // 初始化按钮监听
        function initButtonListeners() {
            // 编辑按钮
            document.getElementById('edit-hotkey-btn').addEventListener('click', function() {
                isEditingHotkey = !isEditingHotkey;
                
                if (isEditingHotkey) {
                    // 进入编辑模式
                    this.textContent = '取消编辑';
                    this.classList.remove('bg-indigo-600', 'hover:bg-indigo-700');
                    this.classList.add('bg-gray-600', 'hover:bg-gray-700');
                    
                    // 禁用按键按钮的点击（只允许键盘操作）
                    Object.values(keyMap).forEach(id => {
                        document.getElementById(id).style.pointerEvents = 'auto';
                    });
                    
                    showToast('编辑模式已启用，可以使用键盘或鼠标选择触发键', 'info');
                } else {
                    // 退出编辑模式
                    this.textContent = '编辑';
                    this.classList.remove('bg-gray-600', 'hover:bg-gray-700');
                    this.classList.add('bg-indigo-600', 'hover:bg-indigo-700');
                    
                    showToast('已退出编辑模式', 'info');
                }
            });
            
            // 按键按钮点击 - 与键盘行为一致
            Object.entries(keyMap).forEach(([key, id]) => {'''

content = content.replace(old_init_buttons, new_init_buttons)

# 6. 修改保存按钮，保存后退出编辑模式
old_save_hotkey = '''            // 保存触发键
            document.getElementById('save-hotkey').addEventListener('click', function() {
                if (selectedKeys.size === 0) {
                    showToast('请先选择触发键', 'warning');
                    return;
                }

                const hotkey = Array.from(selectedKeys).sort().join('+');
                saveSettings({ hotkey });
            });'''

new_save_hotkey = '''            // 保存触发键
            document.getElementById('save-hotkey').addEventListener('click', function() {
                if (selectedKeys.size === 0) {
                    showToast('请先选择触发键', 'warning');
                    return;
                }

                const hotkey = Array.from(selectedKeys).sort().join('+');
                saveSettings({ hotkey });
                
                // 保存后退出编辑模式
                isEditingHotkey = false;
                const editBtn = document.getElementById('edit-hotkey-btn');
                editBtn.textContent = '编辑';
                editBtn.classList.remove('bg-gray-600', 'hover:bg-gray-700');
                editBtn.classList.add('bg-indigo-600', 'hover:bg-indigo-700');
            });'''

content = content.replace(old_save_hotkey, new_save_hotkey)

# 保存文件
with open('settings.html', 'w', encoding='utf-8') as f:
    f.write(content)

print("✅ 已添加编辑模式，避免按键冲突")
print("\n新的工作流程：")
print("1. 点击'编辑'按钮进入编辑模式")
print("2. 使用键盘或鼠标选择触发键")
print("3. 点击'保存触发键设置'")
print("4. 自动退出编辑模式")
print("\n在非编辑模式下，键盘事件不会被拦截，可以正常测试语音输入！")

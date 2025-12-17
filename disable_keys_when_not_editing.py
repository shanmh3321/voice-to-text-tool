#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
在非编辑状态时禁用按键按钮
"""

# 读取现有文件
with open('settings.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. 修改按键按钮的样式，添加禁用状态
old_key_button_style = '''        .key-button {
            transition: all 0.2s ease;
            cursor: pointer;
        }'''

new_key_button_style = '''        .key-button {
            transition: all 0.2s ease;
            cursor: pointer;
        }
        .key-button.disabled {
            opacity: 0.5;
            cursor: not-allowed;
            pointer-events: none;
        }'''

content = content.replace(old_key_button_style, new_key_button_style)

# 2. 在loadSettings后添加初始禁用状态
old_load_settings_end = '''                    // 设置初始选择
                    const keys = currentHotkey.split('+').map(k => k.trim());
                    selectedKeys = new Set(keys);
                    updateSelectedKeysVisual();
                })
                .catch(error => {
                    console.error('加载设置失败:', error);
                    showToast('加载设置失败', 'error');
                });
        }'''

new_load_settings_end = '''                    // 设置初始选择
                    const keys = currentHotkey.split('+').map(k => k.trim());
                    selectedKeys = new Set(keys);
                    updateSelectedKeysVisual();
                    
                    // 初始状态：禁用按键按钮
                    setKeyButtonsEnabled(false);
                })
                .catch(error => {
                    console.error('加载设置失败:', error);
                    showToast('加载设置失败', 'error');
                });
        }'''

content = content.replace(old_load_settings_end, new_load_settings_end)

# 3. 添加setKeyButtonsEnabled函数
old_update_display = '''        // 更新显示
        function updateDisplay() {'''

new_update_display = '''        // 启用/禁用按键按钮
        function setKeyButtonsEnabled(enabled) {
            Object.values(keyMap).forEach(id => {
                const element = document.getElementById(id);
                if (enabled) {
                    element.classList.remove('disabled');
                } else {
                    element.classList.add('disabled');
                }
            });
        }

        // 更新显示
        function updateDisplay() {'''

content = content.replace(old_update_display, new_update_display)

# 4. 修改编辑按钮逻辑，切换按键按钮的启用状态
old_edit_button = '''                if (isEditingHotkey) {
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
                }'''

new_edit_button = '''                if (isEditingHotkey) {
                    // 进入编辑模式
                    this.textContent = '取消编辑';
                    this.classList.remove('bg-indigo-600', 'hover:bg-indigo-700');
                    this.classList.add('bg-gray-600', 'hover:bg-gray-700');

                    // 启用按键按钮
                    setKeyButtonsEnabled(true);

                    showToast('编辑模式已启用，可以使用键盘或鼠标选择触发键', 'info');
                } else {
                    // 退出编辑模式
                    this.textContent = '编辑';
                    this.classList.remove('bg-gray-600', 'hover:bg-gray-700');
                    this.classList.add('bg-indigo-600', 'hover:bg-indigo-700');

                    // 禁用按键按钮
                    setKeyButtonsEnabled(false);

                    showToast('已退出编辑模式', 'info');
                }'''

content = content.replace(old_edit_button, new_edit_button)

# 5. 保存后也要禁用按键按钮
old_save_exit = '''                // 保存后退出编辑模式
                isEditingHotkey = false;
                const editBtn = document.getElementById('edit-hotkey-btn');
                editBtn.textContent = '编辑';
                editBtn.classList.remove('bg-gray-600', 'hover:bg-gray-700');
                editBtn.classList.add('bg-indigo-600', 'hover:bg-indigo-700');'''

new_save_exit = '''                // 保存后退出编辑模式
                isEditingHotkey = false;
                const editBtn = document.getElementById('edit-hotkey-btn');
                editBtn.textContent = '编辑';
                editBtn.classList.remove('bg-gray-600', 'hover:bg-gray-700');
                editBtn.classList.add('bg-indigo-600', 'hover:bg-indigo-700');
                
                // 禁用按键按钮
                setKeyButtonsEnabled(false);'''

content = content.replace(old_save_exit, new_save_exit)

# 保存文件
with open('settings.html', 'w', encoding='utf-8') as f:
    f.write(content)

print("✅ 已添加按键禁用状态")
print("\n新的行为：")
print("• 非编辑状态：按键按钮半透明，不可点击")
print("• 编辑状态：按键按钮正常，可以点击")
print("• 保存后：自动恢复禁用状态")

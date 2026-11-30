#!/bin/bash
set -eu
for t in test_feedback test_feedback_routes test_eink test_ui_r3 test_character_care test_display_options test_keyboard test_detector test_touch_driver test_broadcast test_message_persistence test test_storage test_chat_send; do
    python3 "tests/$t.py"
done

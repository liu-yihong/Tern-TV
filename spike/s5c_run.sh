#!/bin/sh
ffmpeg -hide_banner -loglevel error -f lavfi -i sine=frequency=440:duration=4 -c:a aac -y /tmp/tern_s5_audio.m4a >/dev/null 2>&1; ls -l /tmp/tern_s5_audio.m4a
rm -f /tmp/tern_s5c_state.txt
timeout 10 mpv --no-config --idle=yes --vo=null --ao=null --ytdl=no --load-scripts=no --script=/tmp/tern_s5c_audio_only.lua --msg-level=all=info >/tmp/tern_s5c_mpv.log 2>&1; echo rc=$?
echo === state; cat /tmp/tern_s5c_state.txt 2>/dev/null
echo === log; grep -E 'error|Error|audio|Failed' /tmp/tern_s5c_mpv.log | head -8
rm -f /tmp/tern_s5_audio.m4a

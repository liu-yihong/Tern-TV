#!/bin/sh
rm -f /tmp/tern_s5b_state.txt
timeout 35 mpv --no-config --idle=yes --vo=null --ao=null --network-timeout=3 --load-scripts=no --ytdl=no --script=/tmp/tern_s5b_failover.lua --msg-level=all=info 'http://127.0.0.1:1/nope.m3u8' >/tmp/tern_s5b_mpv.log 2>&1
echo rc=$?
echo === state; cat /tmp/tern_s5b_state.txt 2>/dev/null
echo === log; tail -5 /tmp/tern_s5b_mpv.log

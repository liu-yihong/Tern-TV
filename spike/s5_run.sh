#!/bin/sh
rm -f /tmp/tern_s5_state.txt
timeout 12 mpv --no-config --idle=yes --vo=null --ao=null --network-timeout=3 --script=/tmp/tern_s5_failover.lua --msg-level=all=info 'http://127.0.0.1:1/nope.m3u8' >/tmp/tern_s5_mpv.log 2>&1
echo rc=$?
echo === state; cat /tmp/tern_s5_state.txt 2>/dev/null
echo === log; grep -E 'failed|Failed|error|end-file|http' /tmp/tern_s5_mpv.log | head -10

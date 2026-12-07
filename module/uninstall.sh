#!/system/bin/sh
# COMICFLY ZRAM LZ4KDS 卸载脚本：清理状态并恢复 stock zram
MODDIR=${0%/*}
rm -f /metadata/watchdog/ksu/modules.rc 2>/dev/null
rm -f "$MODDIR/.preinit_ok" "$MODDIR/.hs_boot" "$MODDIR/hybridswap.log" 2>/dev/null
rm -rf /data/adb/comicfly_zram_lz4kds 2>/dev/null
echo "[COMICFLY-ZRAM] uninstall cleanup done"

#!/system/bin/sh
SKIPMOUNT=true
PROPFILE=false
POSTFSDATA=true
LATESTARTSERVICE=true

EXPECT_VER="__EXPECT_VER__"
EXPECT_KREL_RE="^6\.1([.-]|$)"

EXTM_BAD_PROPS="persist.miui.extm.dm_opt.enable persist.sys.xring_extm.enable"

print_modname() {
	ui_print "===================================="
	ui_print " COMICFLY ZRAM LZ4KDS + SDDC"
	ui_print " Linux 6.1 GKI 内核定制版 (XArray Fix)"
	ui_print " LZ4KD + SDDC(REF/ALIAS/DELTA) + Hybridswap"
	ui_print "===================================="
	ui_print " 作者: COMICFLY"
	ui_print " 护盘回写适配 HyperOS extm (2 GiB/天配额)"
	ui_print "===================================="
}

find_resetprop() {
	for p in /data/adb/ksu/bin/resetprop /data/adb/magisk/resetprop /debug_ramdisk/resetprop /sbin/resetprop; do
		[ -x "$p" ] && { echo "$p"; return 0; }
	done
	command -v resetprop 2>/dev/null && return 0
	return 1
}

fix_extm_props() {
	RP=$(find_resetprop)
	if [ -z "$RP" ]; then
		ui_print "- 提示: 找不到 resetprop，跳过 extm 属性清理"
		return 0
	fi
	for prop in $EXTM_BAD_PROPS; do
		val=$($RP get "$prop" 2>/dev/null)
		if [ "$val" = "false" ] || [ "$val" = "0" ]; then
			ui_print "- 清理旧的禁用属性: $prop"
			$RP --delete "$prop" 2>/dev/null
		fi
	done
}

print_modname

KVER=$(uname -r)
ui_print "- 检测到当前内核版本: $KVER"
if [ "$EXPECT_VER" != "__EXPECT_VER__" ] && [ -n "$EXPECT_VER" ]; then
	ui_print "- 模块目标内核版本: $EXPECT_VER"
fi

if ! echo "$KVER" | grep -Eq "$EXPECT_KREL_RE"; then
	ui_print "! 警告: 当前内核版本不是 6.1 ($KVER)"
	ui_print "! 本模块专为 6.1 GKI 内核编译，跨版本可能无法加载"
fi

fix_extm_props

if [ -f "$MODPATH/zram.ko" ]; then
	md5sum "$MODPATH/zram.ko" | cut -d' ' -f1 > "$MODPATH/.ko_md5"
fi

ui_print "- 安装完成，重启手机生效"

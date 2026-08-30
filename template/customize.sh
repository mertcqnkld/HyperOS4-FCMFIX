#!/system/bin/sh
# ====================================================================
# HyperOS FCM Push Notification Fix - Universal Installer
# Supports Pre-Patched Cloud Builds & On-Device DEX Patcher
# ====================================================================

ui_print "***********************************************"
ui_print "*      HyperOS FCM Push Notification Fix      *"
ui_print "*   Universal Framework Patch & Module        *"
ui_print "*   (Multi-ROM OS & Region Adaptive Engine)   *"
ui_print "***********************************************"

STAGE_DIR="/data/local/tmp/fcm_patch_stage_$$"
mkdir -p "$STAGE_DIR"

cleanup() {
    rm -rf "$STAGE_DIR"
}

abort_install() {
    ui_print ""
    ui_print "[!] ERROR: $1"
    ui_print "[!] Aborting installation. Stock system remains 100% untouched."
    cleanup
    abort "$1"
}

# ==========================================
# Pre-Flight Compatibility & ROM Checks
# ==========================================

# 1. Check Android SDK Version (Require Android 13+ / SDK 33+)
API_LEVEL=$(getprop ro.build.version.sdk)
[ -z "$API_LEVEL" ] && API_LEVEL=0

if [ "$API_LEVEL" -lt 33 ]; then
    ui_print ""
    ui_print "[!] INCOMPATIBLE ANDROID VERSION: SDK $API_LEVEL (Android $(getprop ro.build.version.release))"
    ui_print "[!] This surgical patch requires Android 13+ (SDK 33, 34, 35, 36+) for HyperOS."
    abort_install "Unsupported Android version (SDK $API_LEVEL < 33)."
fi

# 2. Check Device Manufacturer & ROM (Xiaomi / Redmi / POCO / HyperOS)
MANUFACTURER=$(getprop ro.product.manufacturer | tr '[:upper:]' '[:lower:]')
BRAND=$(getprop ro.product.brand | tr '[:upper:]' '[:lower:]')
SYS_MANUFACTURER=$(getprop ro.product.system.manufacturer | tr '[:upper:]' '[:lower:]')
VND_MANUFACTURER=$(getprop ro.product.vendor.manufacturer | tr '[:upper:]' '[:lower:]')
ODM_MANUFACTURER=$(getprop ro.product.odm.manufacturer | tr '[:upper:]' '[:lower:]')
MIUI_VER=$(getprop ro.miui.ui.version.name)
HYPEROS_VER=$(getprop ro.mi.os.version.name)
HYPEROS_CODE=$(getprop ro.mi.os.version.code)
INCREMENTAL=$(getprop ro.build.version.incremental)

IS_XIAOMI=false
for _m in "$MANUFACTURER" "$BRAND" "$SYS_MANUFACTURER" "$VND_MANUFACTURER" "$ODM_MANUFACTURER"; do
    case "$_m" in
        *xiaomi*|*redmi*|*poco*|*blackshark*) IS_XIAOMI=true ;;
    esac
done
if [ -n "$MIUI_VER" ] || [ -n "$HYPEROS_VER" ] || [ -n "$HYPEROS_CODE" ]; then
    IS_XIAOMI=true
fi

if [ "$IS_XIAOMI" != "true" ]; then
    ui_print ""
    ui_print "[!] NON-XIAOMI DEVICE DETECTED: $MANUFACTURER $BRAND"
    ui_print "[!] This module is strictly designed for Xiaomi / Redmi / POCO devices running HyperOS."
    abort_install "Non-Xiaomi device detected ($MANUFACTURER)."
fi

# Detect OS & Region Profile
. "$MODPATH/common.sh"
detect_rom_profile
OS_TYPE="$ROM_OS"
REGION_TYPE="$ROM_REGION"

# Guard against unsupported profiles
if ! PROFILE_REASON="$(rom_profile_supported)"; then
    abort_install "$PROFILE_REASON"
fi

# 3. Framework Source Files Verification
SERVICES_STOCK="/system/framework/services.jar"
MIUI_SERVICES_STOCK="$(live_miui_services)"

[ ! -f "$SERVICES_STOCK" ] && abort_install "Missing stock $SERVICES_STOCK"
[ -z "$MIUI_SERVICES_STOCK" ] && abort_install "Missing stock miui-services.jar (Ensure you are on HyperOS/MIUI)"

ui_print "- Device: $(getprop ro.product.model) ($(getprop ro.product.manufacturer))"
ui_print "- OS Target: $OS_TYPE ($REGION_TYPE, $INCREMENTAL, Android $(getprop ro.build.version.release) / SDK $API_LEVEL)"
ui_print "- Found stock services.jar ($(ls -lh "$SERVICES_STOCK" 2>/dev/null | awk '{print $5}'))"
ui_print "- Found stock miui-services.jar ($(ls -lh "$MIUI_SERVICES_STOCK" 2>/dev/null | awk '{print $5}'))"

# Check if Pre-Patched Jars are Bundled in the Module
BUNDLED_PATCHED=0
if [ -f "$MODPATH/system/framework/services.jar" ] && ! is_stock_jar "$MODPATH/system/framework/services.jar"; then
    BUNDLED_PATCHED=1
    ui_print ""
    ui_print "- [OK] Detected pre-patched framework jars in module package."
    ui_print "- Skipping on-device DEX patching (Instant zero-time installation)!"
    cp "$MODPATH/system/framework/services.jar" "$STAGE_DIR/services.jar"
    
    BUNDLED_MIUI=""
    for _bm in "$MODPATH/system/framework/miui-services.jar" \
              "$MODPATH/system/system_ext/framework/miui-services.jar" \
              "$MODPATH/system_ext/framework/miui-services.jar" \
              "$MODPATH/system/product/framework/miui-services.jar" \
              "$MODPATH/product/framework/miui-services.jar"; do
        if [ -f "$_bm" ] && ! is_stock_jar "$_bm"; then
            BUNDLED_MIUI="$_bm"
            break
        fi
    done
    
    if [ -n "$BUNDLED_MIUI" ]; then
        cp "$BUNDLED_MIUI" "$STAGE_DIR/miui-services.jar"
    fi
fi

if [ "$BUNDLED_PATCHED" != "1" ] || [ ! -f "$STAGE_DIR/services.jar" ] || [ ! -f "$STAGE_DIR/miui-services.jar" ]; then
    # 4. Stock Jar Stash — upgrade support
    MODULE_ID="fcm_notification_fix"
    OLD_MOD_DIR="/data/adb/modules/$MODULE_ID"
    STOCK_DIR="$MODPATH/stock"
    STASH_STATUS="none"

    if [ -f "$OLD_MOD_DIR/stock/services.jar" ] && [ -f "$OLD_MOD_DIR/stock/miui-services.jar" ]; then
        mkdir -p "$STOCK_DIR"
        cp -f "$OLD_MOD_DIR/stock/services.jar" "$STOCK_DIR/services.jar"
        cp -f "$OLD_MOD_DIR/stock/miui-services.jar" "$STOCK_DIR/miui-services.jar"
        [ -f "$OLD_MOD_DIR/stock/fingerprint" ] && cp -f "$OLD_MOD_DIR/stock/fingerprint" "$STOCK_DIR/fingerprint"
    fi

    SERVICES_READ="$SERVICES_STOCK"
    MIUI_READ="$MIUI_SERVICES_STOCK"
    USING_STASH=0

    LIVE_IS_STOCK=1
    is_stock_jar "$SERVICES_STOCK" || LIVE_IS_STOCK=0
    is_stock_jar "$MIUI_SERVICES_STOCK" || LIVE_IS_STOCK=0

    CURRENT_FP="$(getprop ro.build.version.incremental)"
    STASHED_FP="$(cat "$STOCK_DIR/fingerprint" 2>/dev/null)"

    if [ "$LIVE_IS_STOCK" != "1" ]; then
        ui_print "- Live framework jars already contain a previous patch"
        if [ -f "$STOCK_DIR/services.jar" ] && [ -f "$STOCK_DIR/miui-services.jar" ] \
            && [ -n "$STASHED_FP" ] && [ "$STASHED_FP" = "$CURRENT_FP" ] \
            && is_stock_jar "$STOCK_DIR/services.jar" && is_stock_jar "$STOCK_DIR/miui-services.jar"; then
            SERVICES_READ="$STOCK_DIR/services.jar"
            MIUI_READ="$STOCK_DIR/miui-services.jar"
            USING_STASH=1
            STASH_STATUS="carried"
            ui_print "- Valid stock stash found (firmware match)"
            ui_print "- Re-patching engine input: stashed stock jars"
        elif [ -n "$STASHED_FP" ] && [ "$STASHED_FP" != "$CURRENT_FP" ]; then
            abort_install "Firmware changed since the stock stash was taken. Disable module, reboot, then re-flash."
        else
            abort_install "No valid stock stash found for a live upgrade. Disable module, reboot, then re-flash."
        fi
    elif [ -d "$STOCK_DIR" ] && [ -n "$STASHED_FP" ] && [ "$STASHED_FP" != "$CURRENT_FP" ]; then
        rm -rf "$STOCK_DIR"
    fi

    if [ "$USING_STASH" != "1" ] && [ "$LIVE_IS_STOCK" = "1" ]; then
        if [ -f "$STOCK_DIR/services.jar" ] && [ "$STASHED_FP" = "$CURRENT_FP" ] \
            && is_stock_jar "$STOCK_DIR/services.jar" && is_stock_jar "$STOCK_DIR/miui-services.jar"; then
            STASH_STATUS="kept"
        else
            FREE_KB=$(df -k /data/adb 2>/dev/null | tail -n 1 | awk '{print $4}')
            NEED_KB=$(( ($(stat -c %s "$SERVICES_STOCK" 2>/dev/null || echo 0) + $(stat -c %s "$MIUI_SERVICES_STOCK" 2>/dev/null || echo 0)) / 1024 + 4096 ))
            if [ "${FREE_KB:-0}" -ge "$NEED_KB" ]; then
                rm -rf "$STOCK_DIR"
                mkdir -p "$STOCK_DIR"
                cp -f "$SERVICES_STOCK" "$STOCK_DIR/services.jar"
                cp -f "$MIUI_SERVICES_STOCK" "$STOCK_DIR/miui-services.jar"
                getprop ro.build.version.incremental > "$STOCK_DIR/fingerprint"
                STASH_STATUS="created"
            else
                STASH_STATUS="skipped"
            fi
        fi
    fi

    ui_print "- Launching on-device DEX patch engine..."
    ui_print ""

    PATCHER_JAR="$MODPATH/tools/patcher.jar"
    [ ! -f "$PATCHER_JAR" ] && abort_install "Patcher engine not found at $PATCHER_JAR"

    execute_patcher_engine "$PATCHER_JAR" "$STAGE_DIR" \
        --services "$SERVICES_READ" \
        --miui-services "$MIUI_READ" \
        --patcher "$PATCHER_JAR" \
        --out-dir "$STAGE_DIR" \
        --sdk "$API_LEVEL" \
        --os "$OS_TYPE" \
        --region "$REGION_TYPE"

    PATCH_STATUS=$?
    if [ $PATCH_STATUS -ne 0 ]; then
        abort_install "Bytecode patch verification failed (exit code $PATCH_STATUS). Check log above."
    fi
fi

if [ ! -f "$STAGE_DIR/services.jar" ] || [ ! -f "$STAGE_DIR/miui-services.jar" ]; then
    abort_install "Patched output JAR files are missing from staging."
fi

ui_print ""
ui_print "- [PASS] All patch checkpoints verified successfully!"
ui_print "- Performing atomic swap into module filesystem..."

mkdir -p "$MODPATH/system/framework"
cp "$STAGE_DIR/services.jar" "$MODPATH/system/framework/services.jar"

for dest in $(module_dest_paths "$MODPATH" "$MIUI_SERVICES_STOCK"); do
    mkdir -p "${dest%/*}"
    cp "$STAGE_DIR/miui-services.jar" "$dest"
done

CONF_FILE="/data/system/fcm_wake.conf"
if [ ! -f "$CONF_FILE" ]; then
    cat <<'EOF' > "$CONF_FILE"
# HyperOS FCM Dynamic Wake Filter Configuration
# Modes: MODE=ALL | MODE=WHITELIST | MODE=BLACKLIST
MODE=ALL
EOF
    chmod 0644 "$CONF_FILE"
    chown system:system "$CONF_FILE" 2>/dev/null || true
    chcon u:object_r:system_data_file:s0 "$CONF_FILE" 2>/dev/null || true
fi

ui_print "- Pre-compiling system_server native AOT cache (dex2oat)..."
if compile_aot_cache "$STAGE_DIR/services.jar" "$SERVICES_STOCK" "$STAGE_DIR/miui-services.jar" "$MIUI_SERVICES_STOCK"; then
    ui_print "- [PASS] Native AOT speed compilation complete."
    rm -f "$MODPATH/wipe_cache_once"
else
    touch "$MODPATH/wipe_cache_once"
fi

getprop ro.build.version.incremental > "$MODPATH/rom.fingerprint"
rm -f "$MODPATH/repatch_pending" "$MODPATH/repatch_failed" "$MODPATH/repatch_reboot" "$MODPATH/repatch_running"
rm -f "$MODPATH/skip_mount"

for jar in "$MODPATH/system/framework/services.jar" $(module_dest_paths "$MODPATH" "$MIUI_SERVICES_STOCK"); do
    [ -f "$jar" ] && set_perm "$jar" 0 0 0644 "u:object_r:system_file:s0"
done
set_perm "$MODPATH/post-fs-data.sh" 0 0 0755
set_perm "$MODPATH/service.sh" 0 0 0755
[ -f "$MODPATH/repatch.sh" ] && set_perm "$MODPATH/repatch.sh" 0 0 0755
[ -f "$MODPATH/common.sh" ] && set_perm "$MODPATH/common.sh" 0 0 0755
[ -f "$MODPATH/tools/patcher" ] && set_perm "$MODPATH/tools/patcher" 0 0 0755
if [ -f "$MODPATH/tools/patcher" ]; then
    ln -sf "tools/patcher" "$MODPATH/patcher" 2>/dev/null || cp -f "$MODPATH/tools/patcher" "$MODPATH/patcher"
    set_perm "$MODPATH/patcher" 0 0 0755
fi

if [ -d "$MODPATH/webroot" ]; then
    set_perm_recursive "$MODPATH/webroot" 0 0 0755 0644
    [ -f "$MODPATH/webroot/cgi-bin/exec" ] && set_perm "$MODPATH/webroot/cgi-bin/exec" 0 0 0755
fi

cleanup

ui_print "- Firmware recorded: $(getprop ro.build.version.incremental)"
ui_print "- [PASS] Installation completed. Module ready to use!"
ui_print "***********************************************"

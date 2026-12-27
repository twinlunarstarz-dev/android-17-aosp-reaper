# Pad Pro A17 arm64 board configuration.
# Pure 64-bit product per owner FULL 64-BIT LOCK and plan v2 sec.1.2.
# Deliberately does NOT inherit build/make/target/board/generic_arm64/BoardConfig.mk:
# that file sets TARGET_2ND_ARCH := arm (verified live), which the ABI policy forbids.

TARGET_ARCH := arm64
TARGET_ARCH_VARIANT := armv8-a
TARGET_CPU_VARIANT := cortex-a53
TARGET_CPU_ABI := arm64-v8a

# Userspace-only stack build (card t_d38e8462 scope item 5: system/vendor_boot).
# Kernel is consumed separately, hash-sealed: Kernel/artifacts/a17-arm64-next/
# silicon-firstlight-candidate/ (task t_b0243f96, Image sha256 5385f80f...).
# Boot/bootimg assembly gated on LK header RE (plan v2 sec.6 gate 3, OQ-5, M4-prep).
TARGET_NO_KERNEL := true

# Standalone /vendor partition (plan v2 sec.1.4 Option P1 static layout).
# Without this explicit set, the unresolved copy-out placeholder resolves to
# system/vendor (board_config.mk:698-700, verified live) i.e. GSI-style merge.
TARGET_COPY_OUT_VENDOR := vendor

# Static partition layout per plan v2 sec.1.4 Option P1 (no super/dynamic partitions).
# Sizes below are RIG placeholders; real device geometry awaits OQ-2 scatter analysis.
BOARD_SYSTEMIMAGE_PARTITION_SIZE := 8589934592
BOARD_VENDORIMAGE_PARTITION_SIZE := 536870912
BOARD_VENDOR_BOOTIMAGE_PARTITION_SIZE := 67108864

BOARD_SYSTEMIMAGE_FILE_SYSTEM_TYPE ?= ext4
BOARD_VENDORIMAGE_FILE_SYSTEM_TYPE ?= ext4
TARGET_USERIMAGES_SPARSE_EXT_DISABLED := true

# AVB off for skeleton: stock-LK compat gating belongs to M4-prep (OQ-5), not here.
BOARD_AVB_ENABLE := false

# Header v4 enables BUILDING_VENDOR_BOOT_IMAGE from source (board_config.mk:534-544).
BOARD_BOOT_HEADER_VERSION := 4

BOARD_SEPOLICY_DIRS += device/padpro/sepolicy

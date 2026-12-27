# Lenovo Tab M10 FHD (TB-X606F), MT6765/MT8768, pure arm64 A17 skeleton.
TARGET_ARCH := arm64
TARGET_ARCH_VARIANT := armv8-a
TARGET_CPU_VARIANT := cortex-a53
TARGET_CPU_ABI := arm64-v8a
TARGET_BOARD_PLATFORM := mt6765
TARGET_BOOTLOADER_BOARD_NAME := mt6765

# Kernel and boot image are separate, hash-sealed inputs.  No sealed Lenovo
# artifact exists yet, so BOARD_PREBUILT_BOOTIMAGE is deliberately not set.
TARGET_NO_KERNEL := true

TARGET_COPY_OUT_VENDOR := vendor
TARGET_COPY_OUT_PRODUCT := product

# Sizes read from AndroidBackup/PARTITION_LAYOUT.tsv
# sha256 05acc056c749fc14652c5cf0cfb9b01ffb0116ed364e39398914c51f5ebc4a07.
BOARD_SYSTEMIMAGE_PARTITION_SIZE := 4085252096
BOARD_VENDORIMAGE_PARTITION_SIZE := 838860800
BOARD_PRODUCTIMAGE_PARTITION_SIZE := 33554432
BOARD_SYSTEMIMAGE_FILE_SYSTEM_TYPE ?= ext4
BOARD_VENDORIMAGE_FILE_SYSTEM_TYPE ?= ext4
BOARD_PRODUCTIMAGE_FILE_SYSTEM_TYPE ?= ext4
TARGET_USERIMAGES_SPARSE_EXT_DISABLED := true

# The backup has no super or vendor_boot partition.  Stock boot is header v2;
# do not enable vendor_boot/header v4 until a replacement boot chain exists.
BOARD_AVB_ENABLE := false
BOARD_BOOT_HEADER_VERSION := 2
BOARD_KERNEL_CMDLINE := bootopt=64S3,32N2,64N2

BOARD_SEPOLICY_DIRS += device/lenovo/achilles6_row_wifi/sepolicy

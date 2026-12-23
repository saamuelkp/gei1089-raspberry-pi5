# boot.cmd : script de demarrage GEI1089 (Raspberry Pi 5, U-Boot)
# Equipe 29 : Samuel Kpetemey
#   dhcp
#   setenv serverip 192.168.98.99
#   tftpboot ${scriptaddr} yankee/boot.scr
#   source ${scriptaddr}
setenv dossier yankee
setenv serverip 192.168.98.99
setenv equipe "29 - Samuel Kpetemey, Rayan Laoumer"
setenv splash_addr 0x10000000

echo
echo ==========================================
echo   GEI1089 - Plateforme Linux embarque
echo   Equipe : ${equipe}
echo ==========================================
echo

tftpboot ${splash_addr} ${dossier}/splash.bmp
cls
setenv splashpos m,m
bmp display ${splash_addr}
setenv stdout serial

tftpboot ${kernel_addr_r}  ${dossier}/Image
tftpboot ${fdt_addr_r}     ${dossier}/bcm2712-rpi-5-b.dtb
tftpboot ${ramdisk_addr_r} ${dossier}/rootfs.cpio.gz
setenv rdsize ${filesize}

setenv stdout serial,vidconsole
cls
setenv bootargs "console=tty1 console=ttyAMA10,115200 earlycon"
booti ${kernel_addr_r} ${ramdisk_addr_r}:${rdsize} ${fdt_addr_r}

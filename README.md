# Raspberry Pi 5 : U-Boot, Buildroot et gyroscope I2C

Projet du cours **GEI1089 – Systèmes d'exploitation embarqués** (UQTR, automne 2026).
Équipe 29 : Samuel Kpetemey, Rayan Laoumer.

Un Raspberry Pi 5 démarre **entièrement par le réseau** : une microSD ne fournit que U-Boot, qui télécharge par TFTP un script de démarrage, un splash screen, le noyau Linux, le Device Tree et un système de fichiers construit avec Buildroot. Sur ce Linux, une application en C lit un gyroscope **PmodGYRO (L3G4200D)** branché en I2C et affiche ses vitesses de rotation en degrés par seconde. L'accès à distance se fait en SSH.

![Schéma de la chaîne de démarrage](integration/schema.svg)

## Résultat

- Démarrage depuis la microSD (3 fichiers) puis téléchargement du reste par TFTP.
- Bannière avec les noms de l'équipe et splash screen affiché par U-Boot pendant les téléchargements.
- Linux ARM64 avec un rootfs **initramfs** (en RAM), sortie HDMI fonctionnelle, SSH (Dropbear).
- Application `gyro` : lit les trois axes via **IIO** et affiche la valeur brute et la vitesse en °/s.

Exemple de sortie sur le Pi, capteur immobile :

```
x: raw= -2395   -20.96 deg/s   y: raw= 245   2.14 deg/s   z: raw= 729   6.30 deg/s
```

## Le trajet de démarrage

1. Le **firmware** du Pi 5 lit `config.txt` sur la microSD et lance `u-boot.bin`.
2. Dans **U-Boot**, on active le réseau et on récupère le script :
   ```
   setenv autoload no
   dhcp
   setenv serverip 192.168.98.99
   tftpboot ${scriptaddr} yankee/boot.scr
   source ${scriptaddr}
   ```
3. Le script **`boot.scr`** affiche la bannière, télécharge et affiche `splash.bmp` (`bmp display`), redirige la console vers le port série (`setenv stdout serial`), puis télécharge l'`Image`, le DTB et `rootfs.cpio.gz` en RAM.
4. `booti ${kernel_addr_r} ${ramdisk_addr_r}:${rdsize} ${fdt_addr_r}` lance Linux avec les trois adresses.
5. Linux décompresse le rootfs en RAM, démarre **Dropbear** (SSH) et affiche le login.

| Sur la microSD (lancé par le firmware) | Sur le serveur TFTP (téléchargé par U-Boot) |
|---|---|
| `u-boot.bin`, `config.txt`, DTB du firmware | `boot.scr`, `splash.bmp`, `Image`, DTB de Linux, `rootfs.cpio.gz` |

`config.txt` :

```
arm_64bit=1
kernel=u-boot.bin
enable_uart=1
```

## Du gyroscope aux degrés par seconde

| Étape | Rôle |
|---|---|
| Câblage | 3,3 V (broche 1), SDA = GPIO2 (broche 3), SCL = GPIO3 (broche 5), GND (broche 6) |
| Device Tree | Le nœud `gyroscope@69` déclare un gyroscope à l'adresse I2C **0x69**. L'I2C ne se découvre pas tout seul, il faut le déclarer |
| Pilote | Pilote ST gyroscope 3 axes (famille `st_gyro`), activé en dur dans le noyau par `linux/gyro.fragment` |
| Vérification | `i2cdetect -y 1` affiche `UU` à 0x69 : l'adresse est prise par un pilote |
| IIO | Le pilote expose le capteur en fichiers dans `/sys/bus/iio/devices/iio:device0` |
| Application | `gyro` lit `in_anglvel_{x,y,z}_raw` et `in_anglvel_scale` |

Conversion : **°/s = raw × scale × 180 / π** (le `scale` est en rad/s par unité, environ 1,527 × 10⁻⁴). Plage du capteur : ±250 °/s. Au repos, le capteur non calibré affiche un décalage stable (environ −21 °/s sur x) : une calibration (soustraire la moyenne au démarrage) pourrait le corriger.

## Problème résolu : écran HDMI noir sous Linux

- **Symptôme** : Linux démarrait (visible sur le port série) mais l'écran restait noir. Le splash, lui, s'affichait, car il est dessiné par U-Boot avec son propre pilote.
- **Cause** : dans le Device Tree généré par Buildroot, les nœuds `hdmi@7ef00700` et `hdmi@7ef05700` avaient `status = "disabled"`. Le noyau ignore ces nœuds, donc le pilote graphique `vc4` n'avait aucune sortie.
- **Solution** : fusionner l'overlay `vc4-kms-v3d-pi5.dtbo` dans le DTB avec `fdtoverlay` (résultat inspecté avec `dtc`) :
  ```
  fdtoverlay -i bcm2712-rpi-5-b.dtb.sans-hdmi -o bcm2712-rpi-5-b.dtb vc4-kms-v3d-pi5.dtbo
  ```
- **À ne pas faire** : blacklister `vc4`, qui est justement le pilote à activer.

## Reconstruire le projet

**1. U-Boot** : compiler la révision `10adf52ed29d31c72fa06c1d9ee311d47c537215` du dépôt U-Boot, avec le correctif fourni par le cours (non redistribué ici), `rpi_arm64_defconfig` et l'option `CMD_BMP` (commande `bmp display`) :

```
make ARCH=arm CROSS_COMPILE=aarch64-linux-gnu- -j$(nproc)
```

**2. Script et splash**

```
mkimage -A arm64 -O linux -T script -C none -n GEI1089 -d demarrage/boot.cmd boot.scr
python3 demarrage/make-splash.py        # génère splash.bmp (1024x576)
```

**3. Buildroot 2026.02.3** : partir de `raspberrypi5_defconfig`, puis appliquer `linux/buildroot_defconfig` (nom d'hôte `yankee29`, Dropbear, rootfs overlay), le fragment `linux/gyro.fragment` et le DTB `linux/bcm2712-rpi-5-b-gyro.dts`. Le mot de passe root est remplacé ici par `CHANGE_ME` : à définir avant de compiler. Résultats dans `output/images` : `Image`, DTB, `rootfs.cpio.gz`.

**4. Application** (cross-compilation statique, car le PC est en x86 et le Pi en ARM64) :

```
aarch64-linux-gnu-gcc -static -o gyro application/gyro.c
```

Le binaire est copié dans l'overlay (`overlay/usr/bin/gyro`) avant de reconstruire le rootfs.

**5. Déploiement** : dépôt sur le serveur avec `sftp` (le Pi, lui, télécharge en TFTP, sans authentification), puis démarrage dans U-Boot avec les commandes ci-dessus.

**6. Validation sur le Pi**

```
hostname            # yankee29
uname -a            # aarch64
ip addr show eth0   # adresse du Pi
gyro                # valeurs du capteur, tourner le capteur pour les voir changer
```

Puis, depuis le PC : `ssh -l root <adresse du Pi>`.

La clé SSH de Dropbear est régénérée à chaque démarrage (le rootfs est en RAM), ce qui provoque l'avertissement « REMOTE HOST IDENTIFICATION HAS CHANGED » : on supprime l'ancienne clé avec `ssh-keygen -R <adresse>`.

## Contenu du dépôt

```
demarrage/     boot.cmd, make-splash.py, config.txt
linux/         buildroot_defconfig, gyro.fragment, bcm2712-rpi-5-b-gyro.dts, vc4-kms-v3d-pi5.dtbo
application/   gyro.c, compile.txt
integration/   schema.svg
```

Les binaires (`u-boot.bin`, `Image`, `rootfs.cpio.gz`, `boot.scr`, `splash.bmp`, exécutable `gyro`) ne sont pas versionnés : ils se reconstruisent avec les étapes ci-dessus.

## Ce que j'ai appris

- La chaîne de démarrage d'un système embarqué, du firmware au login, et le rôle de chaque maillon.
- La différence entre un fichier `.bin` compilé (U-Boot) et un script emballé par `mkimage` (`boot.scr`).
- Le Device Tree : pourquoi un bus I2C doit être décrit, et comment un overlay (`.dtbo`) corrige un DTB.
- Le sous-système IIO du noyau, qui expose un capteur sous forme de fichiers.
- La cross-compilation et l'édition de liens statique pour un rootfs minimal.
- Déboguer par couches : un écran noir ne voulait pas dire un système cassé, seulement un nœud désactivé.

## Limites et pistes d'amélioration

- Calibrer le gyroscope au démarrage.
- Ajouter une interface graphique (par exemple PyQt6) pour tracer les trois axes.
- Rendre le rootfs persistant, ou conserver la clé SSH entre deux démarrages.

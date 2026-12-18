#!/bin/bash
# spirit postinst (electron-builder linux.afterInstall).
# A custom afterInstall REPLACES electron-builder's default template,
# so the update-alternatives symlink and chrome-sandbox handling from
# that template are reproduced here, plus permission healing:
# dpkg upgrades do not reset modes on directories that already exist,
# so a machine that installed the broken-umask 0.4.0 deb kept
# /opt/spirit at 0770 (root-only) even after upgrading to a correct
# package, and the launcher died with "permission denied". Heal modes
# explicitly on every install/upgrade so no prior state can wedge it.

# --- permission healing (the 0.4.0 umask bug) ---
chmod 755 /opt/spirit || true
find /opt/spirit -type d -exec chmod 755 {} + 2>/dev/null || true
chmod 755 /opt/spirit/spirit || true
if [ -f /opt/spirit/chrome-sandbox ]; then
    chown root:root /opt/spirit/chrome-sandbox || true
fi
chmod 644 /usr/share/icons/hicolor/*/apps/spirit.png 2>/dev/null || true
chmod 644 /usr/share/applications/spirit.desktop 2>/dev/null || true

# --- /usr/bin/spirit symlink (from electron-builder default) ---
if type update-alternatives 2>/dev/null >&1; then
    if [ -L '/usr/bin/spirit' -a -e '/usr/bin/spirit' -a "`readlink '/usr/bin/spirit'`" != '/etc/alternatives/spirit' ]; then
        rm -f '/usr/bin/spirit'
    fi
    update-alternatives --install '/usr/bin/spirit' 'spirit' '/opt/spirit/spirit' 100 || ln -sf '/opt/spirit/spirit' '/usr/bin/spirit'
else
    ln -sf '/opt/spirit/spirit' '/usr/bin/spirit'
fi

# --- chrome-sandbox: SUID only where user namespaces don't work ---
if ! { [[ -L /proc/self/ns/user ]] && unshare --user true; }; then
    chmod 4755 '/opt/spirit/chrome-sandbox' || true
else
    chmod 0755 '/opt/spirit/chrome-sandbox' || true
fi

if hash update-mime-database 2>/dev/null; then
    update-mime-database /usr/share/mime || true
fi

if hash update-desktop-database 2>/dev/null; then
    update-desktop-database /usr/share/applications || true
fi

exit 0

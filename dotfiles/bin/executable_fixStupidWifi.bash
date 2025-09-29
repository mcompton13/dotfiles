#!/bin/bash

# Save the HostName for later
COMPUTER_NAME=$(scutil --get ComputerName)

# First shut off the wifi (taken from http://www.dgkapps.com/blog/osx-tips/osx-tips-turn-off-wifi-from-the-command-line)

# Get current wifi device
CURRENT_DEVICE=$(networksetup -listallhardwareports | awk '$3=="Wi-Fi" {getline; print $2}')
echo "Current Wi-Fi Device = '${CURRENT_DEVICE}'"

echo "Shutting off wifi device ${CURRENT_DEVICE}"

# Turn off wifi
networksetup -setairportpower ${CURRENT_DEVICE} off

# Now move network setting files to a backup folder on the desktop
# List of files comes from here: http://osxdaily.com/2016/09/22/fix-wi-fi-problems-macos-sierra/

BACKUP_DIR="${HOME}/Desktop/NetworkConfigBackup"

if [ -e "${BACKUP_DIR}" ]; then
    VERSION=0

    while [ -e "${BACKUP_DIR}${VERSION}" ]; do
        (( VERSION++ ))
    done

    BACKUP_DIR="${BACKUP_DIR}${VERSION}"
fi

echo "Creating backup directory ${BACKUP_DIR}"
mkdir -p "${BACKUP_DIR}"

SYS_CONFIG_DIR="/Library/Preferences/SystemConfiguration/"

echo "Moving network setting files from ${SYS_CONFIG_DIR} to ${BACKUP_DIR}"
echo "Using sudo to move files, enter password if prompted."

sudo mv -v \
 "${SYS_CONFIG_DIR}/com.apple.airport.preferences.plist" \
 "${SYS_CONFIG_DIR}/com.apple.airport.preferences.plist-new" \
 "${SYS_CONFIG_DIR}/com.apple.network.eapolclient.configuration.plist" \
 "${SYS_CONFIG_DIR}/com.apple.wifi.message-tracer.plist" \
 "${SYS_CONFIG_DIR}/NetworkInterfaces.plist" \
 "${SYS_CONFIG_DIR}/preferences.plist" \
 "${SYS_CONFIG_DIR}/preferences.plist.old" \
 "${BACKUP_DIR}" 2>&-

RESTORE_SCRIPT="${BACKUP_DIR}/restore.bash"

echo "#!/bin/bash\n\n# Run this script to restore these files to their original location.\n" > "${RESTORE_SCRIPT}"

echo "Successfully moved the following settings files from ${SYS_CONFIG_DIR} to ${BACKUP_DIR}:"

COPIED_FILES=($(ls -1 ${BACKUP_DIR}))

for (( i = 0 ; i < ${#COPIED_FILES[@]} ; i=$i+1 )); do
    echo -e "\t${COPIED_FILES[${i}]}"
    echo "sudo cp -f ${BACKUP_DIR}/${COPIED_FILES[${i}]} ${SYS_CONFIG_DIR}/." >> "${RESTORE_SCRIPT}"
done

echo "Created restore script ${RESTORE_SCRIPT}"

FIX_HOSTNAME_SCRIPT="${BACKUP_DIR}/fixHostName.bash"
echo "#!/bin/bash\n\n# Deleting/moving the network settings in this file reset the hostname,\nrun this script to restore the previous hostname for the system.\n" > "${FIX_HOSTNAME_SCRIPT}"
echo "sudo scutil --set ComputerName \"${COMPUTER_NAME}\"" >> "${FIX_HOSTNAME_SCRIPT}"

echo "Created script to fix hostname ${FIX_HOSTNAME_SCRIPT}"

# Now restart using the system dialog
# Script came from here: https://apple.stackexchange.com/questions/103571/using-the-terminal-command-to-shutdown-restart-and-sleep-my-mac
echo "To restore the files that were moved, run ${RESTORE_SCRIPT}."
echo "Moving the network settings will delete the hostname, to restore the hostname run ${FIX_HOSTNAME_SCRIPT} after restarting."
echo "Restarting MacOS"
osascript -e 'tell app "loginwindow" to «event aevtrrst»'


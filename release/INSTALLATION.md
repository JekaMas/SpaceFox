# SpaceFox installation

The 0.2.23 release package contains signed FR165 and FR165 Music PRGs and a portable install ZIP. Obtain them from the [0.2.23 GitHub release](https://github.com/JekaMas/SpaceFox/releases/tag/v0.2.23). Its published predecessor is 0.2.22. The [SpaceFox Connect IQ listing](https://apps.garmin.com/apps/7ef095e4-72fe-44cd-bc39-8987b6ab49e3) has its own review and publication status.

For a phone installation, open the Connect IQ listing, install or update SpaceFox, then synchronize the paired watch through Garmin Connect. Confirm version 0.2.23 in the watch-face settings after synchronization.

For a USB installation, download the PRG matching the watch and copy it to `GARMIN/APPS` using a USB data cable. Safely eject, disconnect and select SpaceFox. Check the version in settings. The IQ file is the Store export. The phone installation goes through Connect IQ. Physical settings and cache migration for this release remain unobserved.

On the physical FR165, check the first frame, acquisition, ACTIVE/LOW/OFF, a menu round trip and at least 15 minutes of ordinary use. Check each selected field while walking and after wake. LOW requires the device's Always-On setting. With reminders enabled, observe notification and quiet-mode behavior. Scheduled T0 does not confirm liftoff. If a failure occurs, preserve the private `GARMIN/APPS/LOGS/CIQ_LOG.YML` and rotated backup for diagnosis. Include the SpaceFox version and watch model when reporting it.

English and `https://jekamas.github.io/SpaceFox` are defaults. Active mode has four configurable fields and seconds. Always-on mode shows the map outline and point, clock, date, minute countdown and battery. Accepted data remains available offline, including its validated upcoming queue. A validated inexact announced NET displays `T−` or `T+`. Elapsed time is relative to that announcement and leaves reminder eligibility unchanged. With no announced reference the countdown shows dashes.

The package declares six Garmin permissions. SensorHistory supplies recent heart/stress samples. ComplicationSubscriber supplies current selected complications, including Body Battery. Communications retrieves the public feed, and Background enables scheduled refresh. Notifications supplies enabled launch reminders. UserProfile supplies quiet-time settings. Body Battery availability depends on the watch and its permissions. Reminders are off by default.

In watch settings, use **Field 1–4 → More sources** to select available watch sources. In phone settings, **Selected on watch** uses the last source selected on the watch for that field. Future models require separate qualification.

The [0.2.23 audit](../openspec/changes/audit-all-code-state-memory/PLAN.md) records software observations and the remaining physical acceptance work. Physical installation, phone delivery, wake time and battery use of this corrected release remain unobserved. Keep credentials and private health data out of public reports.

package com.agy.core;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ServiceInfo;
import android.os.Build;

import com.agy.ui.MainActivity;

/** Builds the low-importance ongoing notification (with a Stop action) and enters foreground. */
public final class ForegroundNotification {

    public static final int NOTIFICATION_ID = 9001;
    public static final String CHANNEL_ID = "core_channel";
    public static final String PREF_CORE_ENABLED = "core_enabled";
    private static final int REQ_OPEN_APP = 1001;
    private static final int REQ_STOP_CORE = 1002;

    private ForegroundNotification() {
    }

    public static void initChannel(Context context) {
        if (context == null) return;
        String chName = com.agy.i18n.AppLanguageManager.tr(
                context, "Core", "Núcleo", "النواة", "核心引擎", "核心引擎", "Ядро");
        NotificationManager manager =
                (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && manager != null) {
            NotificationChannel channel = new NotificationChannel(
                    CHANNEL_ID, chName, NotificationManager.IMPORTANCE_LOW);
            manager.createNotificationChannel(channel);
        }
    }

    public static Notification build(Context context) {
        initChannel(context);
        String runningTxt = com.agy.i18n.AppLanguageManager.tr(
                context, "Core running", "Núcleo en ejecución", "النواة قيد التشغيل", "核心引擎运行中", "核心引擎運作中", "Ядро запущено");
        String stopTxt = com.agy.i18n.AppLanguageManager.tr(
                context, "Stop", "Detener", "إيقاف", "停止", "停止", "Стоп");

        int piFlags = Build.VERSION.SDK_INT >= Build.VERSION_CODES.M
                ? (PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE)
                : PendingIntent.FLAG_UPDATE_CURRENT;

        Intent openIntent = context.getPackageManager()
                .getLaunchIntentForPackage(context.getPackageName());
        if (openIntent == null) {
            openIntent = new Intent(context, MainActivity.class);
        }
        openIntent.addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        PendingIntent openPi = PendingIntent.getActivity(context, REQ_OPEN_APP, openIntent, piFlags);

        Intent stopIntent = new Intent(context, CoreServerService.class);
        stopIntent.setAction(CoreServerService.ACTION_STOP);
        PendingIntent stopPi = PendingIntent.getService(context, REQ_STOP_CORE, stopIntent, piFlags);

        int iconId = context.getResources().getIdentifier(
                "ic_notification", "drawable", context.getPackageName());
        if (iconId == 0) {
            iconId = android.R.drawable.stat_notify_sync;
        }

        Notification.Builder builder = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
                ? new Notification.Builder(context, CHANNEL_ID)
                : new Notification.Builder(context);
        builder.setContentTitle("Antigravity")
                .setContentText(runningTxt)
                .setSmallIcon(iconId)
                .setContentIntent(openPi)
                .setOngoing(true);

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            Notification.Action stopAction = new Notification.Action.Builder(
                    null, stopTxt, stopPi).build();
            builder.addAction(stopAction);
        } else {
            @SuppressWarnings("deprecation")
            Notification.Builder ignored = builder.addAction(0, stopTxt, stopPi);
        }

        return builder.build();
    }

    public static void start(Service service) {
        if (service == null) return;
        SharedPreferences prefs = service.getSharedPreferences(
                com.agy.gateway.handlers.NotificationHandler.PREFS_NAME, Context.MODE_PRIVATE);
        boolean enabled = prefs.getBoolean(PREF_CORE_ENABLED, true);
        String chName = com.agy.i18n.AppLanguageManager.tr(
                service, "Core", "Núcleo", "النواة", "核心引擎", "核心引擎", "Ядро");
        String runningTxt = com.agy.i18n.AppLanguageManager.tr(
                service, "Core running", "Núcleo en ejecución", "النواة قيد التشغيل", "核心引擎运行中", "核心引擎運作中", "Ядро запущено");
        String stopTxt = com.agy.i18n.AppLanguageManager.tr(
                service, "Stop", "Detener", "إيقاف", "停止", "停止", "Стоп");

        NotificationManager manager =
                (NotificationManager) service.getSystemService(Service.NOTIFICATION_SERVICE);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && manager != null) {
            NotificationChannel channel = new NotificationChannel(
                    CHANNEL_ID, chName, NotificationManager.IMPORTANCE_LOW);
            manager.createNotificationChannel(channel);
        }

        int piFlags = Build.VERSION.SDK_INT >= Build.VERSION_CODES.M
                ? (PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE)
                : PendingIntent.FLAG_UPDATE_CURRENT;

        Intent openIntent = service.getPackageManager()
                .getLaunchIntentForPackage(service.getPackageName());
        if (openIntent == null) {
            openIntent = new Intent(service, MainActivity.class);
        }
        openIntent.addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        PendingIntent openPi = PendingIntent.getActivity(service, REQ_OPEN_APP, openIntent, piFlags);

        Intent stopIntent = new Intent(service, CoreServerService.class);
        stopIntent.setAction(CoreServerService.ACTION_STOP);
        PendingIntent stopPi = PendingIntent.getService(service, REQ_STOP_CORE, stopIntent, piFlags);

        int iconId = service.getResources().getIdentifier(
                "ic_notification", "drawable", service.getPackageName());
        if (iconId == 0) {
            iconId = android.R.drawable.stat_notify_sync;
        }

        Notification.Builder builder = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
                ? new Notification.Builder(service, CHANNEL_ID)
                : new Notification.Builder(service);
        builder.setContentTitle("Antigravity")
                .setContentText(runningTxt)
                .setSmallIcon(iconId)
                .setContentIntent(openPi)
                .setOngoing(true);

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            Notification.Action stopAction = new Notification.Action.Builder(
                    null, stopTxt, stopPi).build();
            builder.addAction(stopAction);
        } else {
            @SuppressWarnings("deprecation")
            Notification.Builder ignored = builder.addAction(0, stopTxt, stopPi);
        }

        Notification notification = builder.build();
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            service.startForeground(NOTIFICATION_ID, notification,
                    ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);
        } else {
            service.startForeground(NOTIFICATION_ID, notification);
        }

        if (!enabled) {
            hide(service);
        }
    }

    public static void update(Context context) {
        if (context == null) return;
        SharedPreferences prefs = context.getSharedPreferences(
                com.agy.gateway.handlers.NotificationHandler.PREFS_NAME, Context.MODE_PRIVATE);
        boolean enabled = prefs.getBoolean(PREF_CORE_ENABLED, true);
        NotificationManager manager =
                (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        if (manager == null) return;
        if (enabled) {
            manager.notify(NOTIFICATION_ID, build(context));
        } else {
            manager.cancel(NOTIFICATION_ID);
        }
    }

    public static void hide(Context context) {
        if (context == null) return;
        NotificationManager manager =
                (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        if (manager != null) {
            manager.cancel(NOTIFICATION_ID);
        }
    }
}

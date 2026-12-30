package com.mentor.torrentbox;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.os.IBinder;

import androidx.core.app.NotificationCompat;
import androidx.documentfile.provider.DocumentFile;

import org.libtorrent4j.AlertListener;
import org.libtorrent4j.Priority;
import org.libtorrent4j.SessionManager;
import org.libtorrent4j.SessionParams;
import org.libtorrent4j.SettingsPack;
import org.libtorrent4j.TorrentHandle;
import org.libtorrent4j.TorrentInfo;
import org.libtorrent4j.TorrentStatus;
import org.libtorrent4j.alerts.AddTorrentAlert;
import org.libtorrent4j.alerts.Alert;
import org.libtorrent4j.alerts.AlertType;
import org.libtorrent4j.alerts.TorrentFinishedAlert;
import org.libtorrent4j.swig.torrent_flags_t;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

public final class TorrentService extends Service {
    public static final String ACTION_EVENT = "com.mentor.torrentbox.EVENT";
    public static final String ACTION_LOAD_MAGNET = "com.mentor.torrentbox.LOAD_MAGNET";
    public static final String ACTION_LOAD_HTTPS = "com.mentor.torrentbox.LOAD_HTTPS";
    public static final String ACTION_LOAD_FILE = "com.mentor.torrentbox.LOAD_FILE";
    public static final String ACTION_START_SELECTED = "com.mentor.torrentbox.START_SELECTED";
    public static final String ACTION_TOGGLE_PAUSE = "com.mentor.torrentbox.TOGGLE_PAUSE";
    public static final String ACTION_STOP = "com.mentor.torrentbox.STOP";
    public static final String ACTION_EXPORT = "com.mentor.torrentbox.EXPORT";

    public static final String EVENT_METADATA = "metadata";
    public static final String EVENT_STATUS = "status";
    public static final String EVENT_ERROR = "error";
    public static final String EVENT_COMPLETE = "complete";
    public static final String EVENT_EXPORTED = "exported";

    public static final String EXTRA_EVENT = "event";
    public static final String EXTRA_SOURCE = "source";
    public static final String EXTRA_FILE_PATH = "filePath";
    public static final String EXTRA_TREE_URI = "treeUri";
    public static final String EXTRA_SELECTED_INDICES = "selectedIndices";
    public static final String EXTRA_MESSAGE = "message";
    public static final String EXTRA_PROGRESS = "progress";
    public static final String EXTRA_SPEED = "speed";
    public static final String EXTRA_PEERS = "peers";
    public static final String EXTRA_PAUSED = "paused";
    public static final String EXTRA_TRANSFERRED = "transferred";
    public static final String EXTRA_FILE_NAMES = "fileNames";
    public static final String EXTRA_FILE_SIZES = "fileSizes";
    public static final String EXTRA_FILE_INDICES = "fileIndices";
    public static final String EXTRA_TORRENT_NAME = "torrentName";

    private static final String CHANNEL_ID = "mgl_torrent_transfers";
    private static final int NOTIFICATION_ID = 7301;
    private static final long MAX_METADATA_BYTES = 64L * 1024L * 1024L;

    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private final ScheduledExecutorService monitor = Executors.newSingleThreadScheduledExecutor();

    private SessionManager session;
    private TorrentInfo torrentInfo;
    private TorrentHandle handle;
    private File downloadDirectory;
    private int[] selectedIndices = new int[0];
    private volatile boolean paused;
    private volatile boolean completedNotified;
    private volatile String currentName = "Mystery Gift Lucky";
    private volatile String currentMessage = "Waiting for torrent source";

    @Override public void onCreate() {
        super.onCreate();
        createNotificationChannel();
        downloadDirectory = getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
        if (downloadDirectory == null) downloadDirectory = new File(getFilesDir(), "Downloads");
        downloadDirectory = new File(downloadDirectory, "Mystery Gift Lucky");
        if (!downloadDirectory.exists() && !downloadDirectory.mkdirs()) {
            currentMessage = "Cannot create the download folder";
        }
        monitor.scheduleAtFixedRate(this::publishStatusSafely, 1, 1, TimeUnit.SECONDS);
    }

    @Override public int onStartCommand(Intent intent, int flags, int startId) {
        startForeground(NOTIFICATION_ID, buildNotification("Ready for a torrent", 0));
        if (intent == null || intent.getAction() == null) return START_STICKY;

        String action = intent.getAction();
        if (ACTION_LOAD_MAGNET.equals(action)) {
            String source = intent.getStringExtra(EXTRA_SOURCE);
            worker.execute(() -> loadMagnet(source));
        } else if (ACTION_LOAD_HTTPS.equals(action)) {
            String source = intent.getStringExtra(EXTRA_SOURCE);
            worker.execute(() -> loadHttps(source));
        } else if (ACTION_LOAD_FILE.equals(action)) {
            String path = intent.getStringExtra(EXTRA_FILE_PATH);
            worker.execute(() -> loadTorrentFile(path));
        } else if (ACTION_START_SELECTED.equals(action)) {
            int[] indices = intent.getIntArrayExtra(EXTRA_SELECTED_INDICES);
            worker.execute(() -> startSelected(indices));
        } else if (ACTION_TOGGLE_PAUSE.equals(action)) {
            worker.execute(this::togglePause);
        } else if (ACTION_STOP.equals(action)) {
            worker.execute(this::stopTransfer);
        } else if (ACTION_EXPORT.equals(action)) {
            String uri = intent.getStringExtra(EXTRA_TREE_URI);
            worker.execute(() -> exportCompleted(uri));
        }
        return START_STICKY;
    }

    @Override public IBinder onBind(Intent intent) { return null; }

    @Override public void onDestroy() {
        monitor.shutdownNow();
        worker.shutdownNow();
        SessionManager manager = session;
        session = null;
        if (manager != null) {
            new Thread(() -> {
                try { manager.stop(); } catch (Throwable ignored) { }
            }, "MGL-session-stop").start();
        }
        super.onDestroy();
    }

    private void ensureSession() {
        if (session != null) return;
        SessionManager manager = new SessionManager();
        manager.addListener(new AlertListener() {
            @Override public int[] types() { return null; }

            @Override public void alert(Alert<?> alert) {
                try {
                    AlertType type = alert.type();
                    if (type == AlertType.ADD_TORRENT) {
                        AddTorrentAlert added = (AddTorrentAlert) alert;
                        TorrentHandle newHandle = added.handle();
                        if (newHandle != null && newHandle.isValid()) {
                            handle = newHandle;
                            handle.resume();
                            paused = false;
                            currentMessage = "Downloading selected videos";
                            publishStatusSafely();
                        }
                    } else if (type == AlertType.TORRENT_FINISHED) {
                        currentMessage = "Selected videos completed";
                        publishComplete();
                    }
                } catch (Throwable error) {
                    publishError(error.getMessage());
                }
            }
        });

        SettingsPack settings = new SettingsPack();
        settings.setMaxMetadataSize((int) MAX_METADATA_BYTES);
        manager.start(new SessionParams(settings));
        session = manager;
    }

    private void loadMagnet(String magnet) {
        try {
            if (magnet == null || !magnet.trim().startsWith("magnet:?")) {
                throw new IllegalArgumentException("Invalid Magnet URI.");
            }
            resetPreviousTorrent();
            currentMessage = "Connecting to peers to retrieve metadata…";
            publishStatusSafely();
            ensureSession();

            File temp = new File(getCacheDir(), "magnet-metadata");
            if (!temp.exists() && !temp.mkdirs()) throw new IllegalStateException("Cannot create the temporary metadata folder.");
            byte[] metadata = session.fetchMagnet(magnet.trim(), 120, temp);
            if (metadata == null || metadata.length == 0) {
                throw new IllegalStateException("Could not retrieve torrent metadata. The Magnet URI may have no reachable peers.");
            }
            if (metadata.length > MAX_METADATA_BYTES) throw new IllegalArgumentException("Torrent metadata is larger than 64 MB.");
            acceptMetadata(new TorrentInfo(metadata));
        } catch (Throwable error) {
            publishError(error.getMessage());
        }
    }

    private void loadTorrentFile(String path) {
        try {
            if (path == null) throw new IllegalArgumentException("No torrent file was selected.");
            File file = new File(path);
            if (!file.isFile()) throw new IllegalArgumentException("The selected torrent file is unavailable.");
            if (file.length() <= 0 || file.length() > MAX_METADATA_BYTES) throw new IllegalArgumentException("Torrent metadata must be between 1 byte and 64 MB.");
            resetPreviousTorrent();
            currentMessage = "Reading torrent metadata…";
            publishStatusSafely();
            ensureSession();
            acceptMetadata(new TorrentInfo(file));
        } catch (Throwable error) {
            publishError(error.getMessage());
        }
    }

    private void loadHttps(String address) {
        File temp = null;
        try {
            if (address == null || !address.startsWith("https://")) {
                throw new IllegalArgumentException("Only HTTPS torrent URLs are accepted.");
            }
            resetPreviousTorrent();
            currentMessage = "Retrieving the HTTPS torrent file…";
            publishStatusSafely();
            temp = downloadHttpsTorrent(address);
            ensureSession();
            acceptMetadata(new TorrentInfo(temp));
        } catch (Throwable error) {
            publishError(error.getMessage());
        } finally {
            if (temp != null) {
                try { temp.delete(); } catch (Throwable ignored) { }
            }
        }
    }

    private File downloadHttpsTorrent(String address) throws Exception {
        URL current = new URL(address);
        File destination = new File(getCacheDir(), "https-source.torrent");
        for (int redirect = 0; redirect <= 5; redirect++) {
            if (!"https".equalsIgnoreCase(current.getProtocol())) {
                throw new IllegalArgumentException("Torrent URLs and redirects must use HTTPS.");
            }
            HttpURLConnection connection = (HttpURLConnection) current.openConnection();
            connection.setConnectTimeout(15000);
            connection.setReadTimeout(30000);
            connection.setInstanceFollowRedirects(false);
            connection.setRequestProperty("User-Agent", "MysteryGiftLucky/1.3");
            int code = connection.getResponseCode();
            if (code >= 300 && code < 400) {
                String location = connection.getHeaderField("Location");
                connection.disconnect();
                if (location == null) throw new IllegalStateException("The torrent URL returned an invalid redirect.");
                current = new URL(current, location);
                continue;
            }
            if (code < 200 || code >= 300) {
                connection.disconnect();
                throw new IllegalStateException("HTTPS torrent request failed (HTTP " + code + ").");
            }
            long declared = connection.getContentLengthLong();
            if (declared > MAX_METADATA_BYTES) {
                connection.disconnect();
                throw new IllegalArgumentException("Torrent metadata is larger than 64 MB.");
            }
            long total = 0;
            try (InputStream in = connection.getInputStream();
                 OutputStream out = new FileOutputStream(destination, false)) {
                byte[] buffer = new byte[64 * 1024];
                int read;
                while ((read = in.read(buffer)) != -1) {
                    total += read;
                    if (total > MAX_METADATA_BYTES) throw new IllegalArgumentException("Torrent metadata is larger than 64 MB.");
                    out.write(buffer, 0, read);
                }
            } finally {
                connection.disconnect();
            }
            if (total == 0) throw new IllegalStateException("The HTTPS source returned an empty file.");
            return destination;
        }
        throw new IllegalStateException("Too many HTTPS redirects.");
    }

    private void acceptMetadata(TorrentInfo info) {
        if (info == null || !info.isValid()) throw new IllegalArgumentException("The torrent metadata is invalid.");
        torrentInfo = info;
        FileStorageSnapshot snapshot = readVideoEntries(info);
        if (snapshot.indices.length == 0) {
            throw new IllegalArgumentException("This torrent does not contain a supported video file.");
        }
        selectedIndices = new int[0];
        completedNotified = false;
        currentName = info.name();
        currentMessage = "Torrent metadata loaded";
        Intent event = new Intent(ACTION_EVENT);
        event.setPackage(getPackageName());
        event.putExtra(EXTRA_EVENT, EVENT_METADATA);
        event.putExtra(EXTRA_TORRENT_NAME, currentName);
        event.putExtra(EXTRA_FILE_NAMES, snapshot.names);
        event.putExtra(EXTRA_FILE_SIZES, snapshot.sizes);
        event.putExtra(EXTRA_FILE_INDICES, snapshot.indices);
        sendBroadcast(event);
        publishStatusSafely();
    }

    private FileStorageSnapshot readVideoEntries(TorrentInfo info) {
        org.libtorrent4j.FileStorage storage = info.files();
        List<String> names = new ArrayList<>();
        List<Long> sizes = new ArrayList<>();
        List<Integer> indices = new ArrayList<>();
        for (int i = 0; i < info.numFiles(); i++) {
            if (storage.padFileAt(i)) continue;
            String path = storage.filePath(i);
            if (!isVideo(path)) continue;
            names.add(path);
            sizes.add(storage.fileSize(i));
            indices.add(i);
        }
        String[] nameArray = names.toArray(new String[0]);
        long[] sizeArray = new long[sizes.size()];
        int[] indexArray = new int[indices.size()];
        for (int i = 0; i < sizes.size(); i++) {
            sizeArray[i] = sizes.get(i);
            indexArray[i] = indices.get(i);
        }
        return new FileStorageSnapshot(nameArray, sizeArray, indexArray);
    }

    private boolean isVideo(String path) {
        String lower = path.toLowerCase(Locale.ROOT);
        String[] extensions = {".mp4", ".mkv", ".mov", ".webm", ".avi", ".m4v", ".ts", ".mpeg", ".mpg", ".3gp", ".wmv", ".flv"};
        for (String extension : extensions) if (lower.endsWith(extension)) return true;
        return false;
    }

    private void startSelected(int[] indices) {
        try {
            if (torrentInfo == null) throw new IllegalStateException("Load a torrent before starting the download.");
            if (indices == null || indices.length == 0) throw new IllegalArgumentException("Select at least one video.");
            resetActiveHandle();
            Set<Integer> selected = new HashSet<>();
            for (int index : indices) {
                if (index < 0 || index >= torrentInfo.numFiles()) throw new IllegalArgumentException("The selected file list is invalid.");
                selected.add(index);
            }
            selectedIndices = new int[selected.size()];
            int cursor = 0;
            for (Integer index : selected) selectedIndices[cursor++] = index;

            Priority[] priorities = Priority.array(Priority.IGNORE, torrentInfo.numFiles());
            for (int index : selectedIndices) priorities[index] = Priority.TOP_PRIORITY;

            currentMessage = "Adding selected files to the torrent session…";
            paused = false;
            completedNotified = false;
            publishStatusSafely();
            session.download(torrentInfo, downloadDirectory, null, priorities, null, new torrent_flags_t());
        } catch (Throwable error) {
            publishError(error.getMessage());
        }
    }

    private void togglePause() {
        try {
            if (handle == null || !handle.isValid()) {
                publishError("There is no active transfer to pause or resume.");
                return;
            }
            if (paused) {
                handle.resume();
                paused = false;
                currentMessage = "Downloading selected videos";
            } else {
                handle.pause();
                paused = true;
                currentMessage = "Download paused";
            }
            publishStatusSafely();
        } catch (Throwable error) {
            publishError(error.getMessage());
        }
    }

    private void stopTransfer() {
        try {
            if (handle != null && handle.isValid() && session != null) session.remove(handle);
            handle = null;
            paused = false;
            selectedIndices = new int[0];
            currentMessage = "Transfer stopped";
            publishStatusSafely();
        } catch (Throwable error) {
            publishError(error.getMessage());
        }
    }

    private void resetPreviousTorrent() {
        resetActiveHandle();
        torrentInfo = null;
        selectedIndices = new int[0];
        completedNotified = false;
    }

    private void resetActiveHandle() {
        if (handle != null && handle.isValid() && session != null) {
            try { session.remove(handle); } catch (Throwable ignored) { }
        }
        handle = null;
        paused = false;
    }

    private void publishStatusSafely() {
        try {
            TorrentHandle current = handle;
            if (current != null && current.isValid()) {
                TorrentStatus status = current.status();
                long[] fileProgress = current.fileProgress(TorrentHandle.PIECE_GRANULARITY);
                long total = 0;
                long done = 0;
                if (torrentInfo != null) {
                    org.libtorrent4j.FileStorage storage = torrentInfo.files();
                    for (int index : selectedIndices) {
                        long size = storage.fileSize(index);
                        total += size;
                        if (index < fileProgress.length) done += Math.min(size, fileProgress[index]);
                    }
                }
                int percent = total <= 0 ? Math.round(status.progress() * 100f) : (int) Math.min(100, (done * 100L) / total);
                sendStatus(currentMessage, percent, status.downloadPayloadRate(), status.numPeers(), paused,
                        formatBytes(done) + " / " + formatBytes(total));
                updateNotification(currentMessage, percent);
                if (total > 0 && done >= total && !completedNotified) {
                    completedNotified = true;
                    publishComplete();
                }
            } else {
                sendStatus(currentMessage, 0, 0L, 0, paused, "No active transfer");
                updateNotification(currentMessage, 0);
            }
        } catch (Throwable error) {
            // A torrent can be removed while the periodic snapshot is being read.
        }
    }

    private void publishComplete() {
        currentMessage = "Selected videos completed";
        Intent event = new Intent(ACTION_EVENT);
        event.setPackage(getPackageName());
        event.putExtra(EXTRA_EVENT, EVENT_COMPLETE);
        sendBroadcast(event);
        publishStatusSafely();
    }

    private void publishError(String message) {
        currentMessage = message == null || message.trim().isEmpty() ? "Torrent operation failed." : message;
        Intent event = new Intent(ACTION_EVENT);
        event.setPackage(getPackageName());
        event.putExtra(EXTRA_EVENT, EVENT_ERROR);
        event.putExtra(EXTRA_MESSAGE, currentMessage);
        sendBroadcast(event);
        updateNotification(currentMessage, 0);
    }

    private void sendStatus(String message, int progress, long speed, int peers, boolean isPaused, String transferred) {
        Intent event = new Intent(ACTION_EVENT);
        event.setPackage(getPackageName());
        event.putExtra(EXTRA_EVENT, EVENT_STATUS);
        event.putExtra(EXTRA_MESSAGE, message);
        event.putExtra(EXTRA_PROGRESS, progress);
        event.putExtra(EXTRA_SPEED, speed);
        event.putExtra(EXTRA_PEERS, peers);
        event.putExtra(EXTRA_PAUSED, isPaused);
        event.putExtra(EXTRA_TRANSFERRED, transferred);
        sendBroadcast(event);
    }

    private void exportCompleted(String treeUriString) {
        try {
            if (treeUriString == null) throw new IllegalArgumentException("Choose an export folder first.");
            if (torrentInfo == null || selectedIndices.length == 0) throw new IllegalStateException("There are no selected video files to export.");
            Uri treeUri = Uri.parse(treeUriString);
            DocumentFile root = DocumentFile.fromTreeUri(this, treeUri);
            if (root == null || !root.canWrite()) throw new IllegalStateException("The selected folder is not writable.");

            org.libtorrent4j.FileStorage storage = torrentInfo.files();
            long[] progress = handle != null && handle.isValid() ? handle.fileProgress(TorrentHandle.PIECE_GRANULARITY) : new long[0];
            int exported = 0;
            int skipped = 0;
            for (int index : selectedIndices) {
                long expected = storage.fileSize(index);
                File source = new File(downloadDirectory, storage.filePath(index));
                boolean completeByProgress = index < progress.length && progress[index] >= expected;
                if (!source.isFile() || source.length() < expected || (!completeByProgress && expected > 0)) {
                    skipped++;
                    continue;
                }
                String relative = storage.filePath(index).replace('\\', '/');
                String[] parts = relative.split("/");
                DocumentFile parent = root;
                for (int p = 0; p < parts.length - 1; p++) {
                    if (parts[p].isEmpty() || ".".equals(parts[p]) || "..".equals(parts[p])) throw new IllegalStateException("Unsafe path in torrent metadata.");
                    DocumentFile folder = parent.findFile(parts[p]);
                    if (folder == null) folder = parent.createDirectory(parts[p]);
                    if (folder == null) throw new IllegalStateException("Could not create export folder: " + parts[p]);
                    parent = folder;
                }
                String fileName = parts[parts.length - 1];
                DocumentFile existing = parent.findFile(fileName);
                if (existing != null) existing.delete();
                DocumentFile destination = parent.createFile("video/*", fileName);
                if (destination == null) throw new IllegalStateException("Could not create export file: " + fileName);
                try (InputStream in = new java.io.FileInputStream(source);
                     OutputStream out = getContentResolver().openOutputStream(destination.getUri(), "w")) {
                    if (out == null) throw new IllegalStateException("Could not open the export destination.");
                    byte[] buffer = new byte[1024 * 1024];
                    int read;
                    while ((read = in.read(buffer)) != -1) out.write(buffer, 0, read);
                }
                exported++;
            }
            String message = "Exported " + exported + " video(s)" + (skipped > 0 ? "; " + skipped + " incomplete file(s) skipped." : ".");
            Intent event = new Intent(ACTION_EVENT);
            event.setPackage(getPackageName());
            event.putExtra(EXTRA_EVENT, EVENT_EXPORTED);
            event.putExtra(EXTRA_MESSAGE, message);
            sendBroadcast(event);
        } catch (Throwable error) {
            publishError(error.getMessage());
        }
    }

    private void createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationChannel channel = new NotificationChannel(CHANNEL_ID, "Torrent transfers", NotificationManager.IMPORTANCE_LOW);
            channel.setDescription("Background downloads from selected torrent files");
            NotificationManager manager = getSystemService(NotificationManager.class);
            if (manager != null) manager.createNotificationChannel(channel);
        }
    }

    private Notification buildNotification(String message, int progress) {
        Intent open = new Intent(this, MainActivity.class);
        PendingIntent content = PendingIntent.getActivity(this, 1, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        Intent pauseIntent = new Intent(this, TorrentService.class).setAction(ACTION_TOGGLE_PAUSE);
        PendingIntent pause = PendingIntent.getService(this, 2, pauseIntent, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        Intent stopIntent = new Intent(this, TorrentService.class).setAction(ACTION_STOP);
        PendingIntent stop = PendingIntent.getService(this, 3, stopIntent, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

        NotificationCompat.Builder builder = new NotificationCompat.Builder(this, CHANNEL_ID)
                .setSmallIcon(android.R.drawable.stat_sys_download)
                .setContentTitle(currentName)
                .setContentText(message)
                .setContentIntent(content)
                .setOngoing(handle != null || torrentInfo != null)
                .setOnlyAlertOnce(true)
                .setPriority(NotificationCompat.PRIORITY_LOW)
                .setProgress(100, Math.max(0, Math.min(100, progress)), false)
                .addAction(android.R.drawable.ic_media_pause, paused ? "Resume" : "Pause", pause)
                .addAction(android.R.drawable.ic_menu_close_clear_cancel, "Stop", stop);
        return builder.build();
    }

    private void updateNotification(String message, int progress) {
        NotificationManager manager = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        if (manager != null) manager.notify(NOTIFICATION_ID, buildNotification(message, progress));
    }

    private static String formatBytes(long bytes) {
        if (bytes >= 1024L * 1024L * 1024L) return String.format(Locale.US, "%.2f GB", bytes / (1024d * 1024d * 1024d));
        if (bytes >= 1024L * 1024L) return String.format(Locale.US, "%.1f MB", bytes / (1024d * 1024d));
        if (bytes >= 1024L) return String.format(Locale.US, "%.0f KB", bytes / 1024d);
        return bytes + " B";
    }

    private static final class FileStorageSnapshot {
        final String[] names;
        final long[] sizes;
        final int[] indices;
        FileStorageSnapshot(String[] names, long[] sizes, int[] indices) {
            this.names = names;
            this.sizes = sizes;
            this.indices = indices;
        }
    }
}

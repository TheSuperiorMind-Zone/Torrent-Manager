package com.mentor.torrentbox;

import android.Manifest;
import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.ClipData;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.OpenableColumns;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import androidx.core.content.ContextCompat;

import java.io.File;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public final class MainActivity extends Activity {
    private static final int REQUEST_TORRENT = 4101;
    private static final int REQUEST_EXPORT = 4102;
    private static final int REQUEST_NOTIFICATIONS = 4103;
    private static final long MAX_TORRENT_BYTES = 64L * 1024L * 1024L;

    private final List<FileRow> rows = new ArrayList<>();
    private final Map<Integer, CheckBox> checkBoxes = new HashMap<>();
    private EditText sourceInput;
    private EditText filterInput;
    private LinearLayout fileList;
    private TextView stateText;
    private TextView detailsText;
    private TextView speedText;
    private ProgressBar progressBar;
    private Button pauseButton;
    private boolean receiverRegistered;

    private final BroadcastReceiver events = new BroadcastReceiver() {
        @Override public void onReceive(Context context, Intent intent) {
            String event = intent.getStringExtra(TorrentService.EXTRA_EVENT);
            if (TorrentService.EVENT_METADATA.equals(event)) {
                showMetadata(intent);
            } else if (TorrentService.EVENT_STATUS.equals(event)) {
                showStatus(intent);
            } else if (TorrentService.EVENT_ERROR.equals(event)) {
                String message = intent.getStringExtra(TorrentService.EXTRA_MESSAGE);
                stateText.setText(message == null ? "Transfer error" : message);
                Toast.makeText(MainActivity.this, message == null ? "Torrent error" : message, Toast.LENGTH_LONG).show();
            } else if (TorrentService.EVENT_COMPLETE.equals(event)) {
                stateText.setText("Selected videos completed");
                progressBar.setProgress(100);
                speedText.setText("Ready to export");
            } else if (TorrentService.EVENT_EXPORTED.equals(event)) {
                String message = intent.getStringExtra(TorrentService.EXTRA_MESSAGE);
                Toast.makeText(MainActivity.this, message == null ? "Export complete" : message, Toast.LENGTH_LONG).show();
            }
        }
    };

    @Override protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        buildInterface();
        registerEvents();
        requestNotificationPermission();
        handleIncomingIntent(getIntent());
    }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        handleIncomingIntent(intent);
    }

    @Override protected void onDestroy() {
        if (receiverRegistered) {
            try { unregisterReceiver(events); } catch (IllegalArgumentException ignored) { }
            receiverRegistered = false;
        }
        super.onDestroy();
    }

    private void registerEvents() {
        IntentFilter filter = new IntentFilter(TorrentService.ACTION_EVENT);
        if (Build.VERSION.SDK_INT >= 33) {
            registerReceiver(events, filter, Context.RECEIVER_NOT_EXPORTED);
        } else {
            registerReceiver(events, filter);
        }
        receiverRegistered = true;
    }

    private void requestNotificationPermission() {
        if (Build.VERSION.SDK_INT >= 33 &&
                checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQUEST_NOTIFICATIONS);
        }
    }

    private void buildInterface() {
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        scroll.setBackgroundColor(Color.rgb(16, 17, 26));

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(18), dp(20), dp(18), dp(28));
        scroll.addView(root);

        TextView eyebrow = text("TORRENT CLIENT  •  SELECTIVE DOWNLOAD", 11, 0xFF9C91FF, true);
        root.addView(eyebrow);

        TextView title = text("Mystery Gift Lucky", 28, Color.WHITE, true);
        title.setPadding(0, dp(5), 0, 0);
        root.addView(title);

        TextView subtitle = text("Choose the videos you need. Keep the rest untouched.", 13, 0xFFADB0C4, false);
        subtitle.setPadding(0, dp(4), 0, dp(18));
        root.addView(subtitle);

        LinearLayout sourceCard = card(root);
        sourceCard.addView(text("TORRENT SOURCE", 11, 0xFF9C91FF, true));
        sourceInput = new EditText(this);
        sourceInput.setSingleLine(false);
        sourceInput.setMinLines(2);
        sourceInput.setHint("Paste a Magnet URI or HTTPS .torrent URL");
        sourceInput.setHintTextColor(0xFF70758B);
        sourceInput.setTextColor(Color.WHITE);
        sourceInput.setTextSize(14);
        sourceInput.setPadding(dp(12), dp(10), dp(12), dp(10));
        sourceInput.setBackground(roundRect(0xFF171A28, dp(12)));
        LinearLayout.LayoutParams inputParams = new LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT);
        inputParams.topMargin = dp(12);
        sourceCard.addView(sourceInput, inputParams);

        LinearLayout sourceButtons = new LinearLayout(this);
        sourceButtons.setOrientation(LinearLayout.HORIZONTAL);
        sourceButtons.setGravity(Gravity.CENTER_VERTICAL);
        sourceButtons.setPadding(0, dp(12), 0, 0);
        sourceCard.addView(sourceButtons);
        Button loadButton = button("Load source", true);
        sourceButtons.addView(loadButton, weightParams(1, 0, dp(44)));
        Button pickButton = button("Choose .torrent", false);
        LinearLayout.LayoutParams pickParams = weightParams(1, dp(8), dp(44));
        sourceButtons.addView(pickButton, pickParams);
        loadButton.setOnClickListener(v -> loadPastedSource());
        pickButton.setOnClickListener(v -> chooseTorrent());

        LinearLayout statusCard = card(root);
        LinearLayout statusTop = new LinearLayout(this);
        statusTop.setOrientation(LinearLayout.HORIZONTAL);
        statusTop.setGravity(Gravity.CENTER_VERTICAL);
        statusCard.addView(statusTop);
        stateText = text("Waiting for a source", 14, Color.WHITE, true);
        statusTop.addView(stateText, new LinearLayout.LayoutParams(0, -2, 1));
        speedText = text("—", 12, 0xFF9C91FF, true);
        statusTop.addView(speedText);
        progressBar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        progressBar.setMax(100);
        progressBar.setProgress(0);
        progressBar.setProgressTintList(android.content.res.ColorStateList.valueOf(0xFF8B7CFF));
        progressBar.setProgressBackgroundTintList(android.content.res.ColorStateList.valueOf(0xFF303246));
        LinearLayout.LayoutParams progressParams = new LinearLayout.LayoutParams(-1, dp(7));
        progressParams.topMargin = dp(14);
        statusCard.addView(progressBar, progressParams);
        detailsText = text("No torrent loaded", 12, 0xFFADB0C4, false);
        detailsText.setPadding(0, dp(10), 0, 0);
        statusCard.addView(detailsText);

        LinearLayout filesCard = card(root);
        LinearLayout fileHeader = new LinearLayout(this);
        fileHeader.setOrientation(LinearLayout.HORIZONTAL);
        fileHeader.setGravity(Gravity.CENTER_VERTICAL);
        filesCard.addView(fileHeader);
        TextView filesTitle = text("VIDEO FILES", 11, 0xFF9C91FF, true);
        fileHeader.addView(filesTitle, new LinearLayout.LayoutParams(0, -2, 1));
        Button selectVisible = button("Select visible", false);
        fileHeader.addView(selectVisible, new LinearLayout.LayoutParams(-2, dp(36)));
        selectVisible.setOnClickListener(v -> toggleVisibleSelection());

        filterInput = new EditText(this);
        filterInput.setSingleLine(true);
        filterInput.setHint("Filter by filename or folder");
        filterInput.setHintTextColor(0xFF70758B);
        filterInput.setTextColor(Color.WHITE);
        filterInput.setTextSize(13);
        filterInput.setPadding(dp(12), dp(8), dp(12), dp(8));
        filterInput.setBackground(roundRect(0xFF171A28, dp(10)));
        LinearLayout.LayoutParams filterParams = new LinearLayout.LayoutParams(-1, dp(44));
        filterParams.topMargin = dp(12);
        filesCard.addView(filterInput, filterParams);

        fileList = new LinearLayout(this);
        fileList.setOrientation(LinearLayout.VERTICAL);
        LinearLayout.LayoutParams listParams = new LinearLayout.LayoutParams(-1, -2);
        listParams.topMargin = dp(8);
        filesCard.addView(fileList, listParams);
        filterInput.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int start, int count, int after) { }
            @Override public void onTextChanged(CharSequence s, int start, int before, int count) { applyFilter(); }
            @Override public void afterTextChanged(Editable s) { }
        });

        LinearLayout actionCard = card(root);
        LinearLayout row1 = new LinearLayout(this);
        row1.setOrientation(LinearLayout.HORIZONTAL);
        actionCard.addView(row1);
        Button start = button("Start selected", true);
        row1.addView(start, weightParams(1, 0, dp(46)));
        pauseButton = button("Pause", false);
        row1.addView(pauseButton, weightParams(1, dp(8), dp(46)));
        Button stop = button("Stop", false);
        LinearLayout.LayoutParams stopParams = weightParams(1, dp(8), dp(46));
        row1.addView(stop, stopParams);
        start.setOnClickListener(v -> startSelected());
        pauseButton.setOnClickListener(v -> sendServiceAction(TorrentService.ACTION_TOGGLE_PAUSE));
        stop.setOnClickListener(v -> sendServiceAction(TorrentService.ACTION_STOP));

        Button export = button("Export completed videos", false);
        LinearLayout.LayoutParams exportParams = new LinearLayout.LayoutParams(-1, dp(44));
        exportParams.topMargin = dp(10);
        actionCard.addView(export, exportParams);
        export.setOnClickListener(v -> chooseExportFolder());

        TextView privacy = text("Downloads stay in app storage until exported. Only HTTPS torrent URLs are accepted.", 11, 0xFF73798F, false);
        privacy.setPadding(dp(2), dp(12), dp(2), 0);
        root.addView(privacy);

        setContentView(scroll);
    }

    private void handleIncomingIntent(Intent intent) {
        if (intent == null) return;
        String value = null;
        if (Intent.ACTION_VIEW.equals(intent.getAction()) && intent.getData() != null) {
            Uri data = intent.getData();
            if ("magnet".equalsIgnoreCase(data.getScheme()) || "https".equalsIgnoreCase(data.getScheme())) {
                value = data.toString();
            } else {
                copyTorrentUri(data);
                return;
            }
        } else if (Intent.ACTION_SEND.equals(intent.getAction())) {
            CharSequence shared = intent.getCharSequenceExtra(Intent.EXTRA_TEXT);
            if (shared != null) value = shared.toString().trim();
            if (value == null && intent.getParcelableExtra(Intent.EXTRA_STREAM) != null) {
                Uri stream = intent.getParcelableExtra(Intent.EXTRA_STREAM);
                if (stream != null) copyTorrentUri(stream);
                return;
            }
        }
        if (value != null) {
            sourceInput.setText(value);
            if (value.startsWith("magnet:?") || value.startsWith("https://")) {
                loadPastedSource();
            }
        }
    }

    private void loadPastedSource() {
        String source = sourceInput.getText().toString().trim();
        if (source.startsWith("magnet:?")) {
            sendService(TorrentService.ACTION_LOAD_MAGNET, TorrentService.EXTRA_SOURCE, source);
        } else if (source.startsWith("https://")) {
            sendService(TorrentService.ACTION_LOAD_HTTPS, TorrentService.EXTRA_SOURCE, source);
        } else {
            Toast.makeText(this, "Paste a Magnet URI or an HTTPS URL to a .torrent file.", Toast.LENGTH_LONG).show();
        }
    }

    private void chooseTorrent() {
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        intent.setType("*/*");
        startActivityForResult(intent, REQUEST_TORRENT);
    }

    private void chooseExportFolder() {
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);
        startActivityForResult(intent, REQUEST_EXPORT);
    }

    @Override protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (resultCode != RESULT_OK || data == null || data.getData() == null) return;
        Uri uri = data.getData();
        if (requestCode == REQUEST_TORRENT) {
            copyTorrentUri(uri);
        } else if (requestCode == REQUEST_EXPORT) {
            try { getContentResolver().takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION); } catch (SecurityException ignored) { }
            sendService(TorrentService.ACTION_EXPORT, TorrentService.EXTRA_TREE_URI, uri.toString());
        }
    }

    private void copyTorrentUri(Uri uri) {
        try {
            File target = new File(getCacheDir(), "selected-source.torrent");
            long total = 0;
            try (InputStream in = getContentResolver().openInputStream(uri);
                 OutputStream out = new java.io.FileOutputStream(target)) {
                if (in == null) throw new IllegalStateException("Cannot open the selected torrent file.");
                byte[] buffer = new byte[64 * 1024];
                int read;
                while ((read = in.read(buffer)) != -1) {
                    total += read;
                    if (total > MAX_TORRENT_BYTES) throw new IllegalArgumentException("Torrent metadata is larger than 64 MB.");
                    out.write(buffer, 0, read);
                }
            }
            sendService(TorrentService.ACTION_LOAD_FILE, TorrentService.EXTRA_FILE_PATH, target.getAbsolutePath());
        } catch (Exception e) {
            Toast.makeText(this, e.getMessage() == null ? "Could not read the torrent file." : e.getMessage(), Toast.LENGTH_LONG).show();
        }
    }

    private void showMetadata(Intent intent) {
        rows.clear();
        checkBoxes.clear();
        String[] names = intent.getStringArrayExtra(TorrentService.EXTRA_FILE_NAMES);
        long[] sizes = intent.getLongArrayExtra(TorrentService.EXTRA_FILE_SIZES);
        int[] indices = intent.getIntArrayExtra(TorrentService.EXTRA_FILE_INDICES);
        if (names != null && sizes != null && indices != null) {
            int count = Math.min(names.length, Math.min(sizes.length, indices.length));
            for (int i = 0; i < count; i++) rows.add(new FileRow(indices[i], names[i], sizes[i]));
        }
        rebuildFileList();
        String name = intent.getStringExtra(TorrentService.EXTRA_TORRENT_NAME);
        stateText.setText("Torrent metadata loaded");
        detailsText.setText((name == null ? "Torrent" : name) + "  •  " + rows.size() + " video file(s)");
        progressBar.setProgress(0);
        speedText.setText("Ready");
    }

    private void showStatus(Intent intent) {
        String state = intent.getStringExtra(TorrentService.EXTRA_MESSAGE);
        if (state != null) stateText.setText(state);
        progressBar.setProgress(intent.getIntExtra(TorrentService.EXTRA_PROGRESS, 0));
        long speed = intent.getLongExtra(TorrentService.EXTRA_SPEED, 0L);
        int peers = intent.getIntExtra(TorrentService.EXTRA_PEERS, 0);
        speedText.setText(formatRate(speed));
        detailsText.setText(peers + " peers  •  " + formatRate(speed) + "  •  " + intent.getStringExtra(TorrentService.EXTRA_TRANSFERRED));
        if (pauseButton != null) pauseButton.setText(intent.getBooleanExtra(TorrentService.EXTRA_PAUSED, false) ? "Resume" : "Pause");
    }

    private void rebuildFileList() {
        fileList.removeAllViews();
        checkBoxes.clear();
        for (FileRow row : rows) {
            CheckBox check = new CheckBox(this);
            check.setText(row.name + "   ·   " + formatBytes(row.size));
            check.setTextColor(0xFFE8E9F1);
            check.setTextSize(12);
            check.setButtonTintList(android.content.res.ColorStateList.valueOf(0xFF9C91FF));
            check.setPadding(dp(2), dp(4), dp(2), dp(4));
            check.setChecked(true);
            fileList.addView(check, new LinearLayout.LayoutParams(-1, -2));
            check.setTag(row.index);
            checkBoxes.put(row.index, check);
        }
        applyFilter();
    }

    private void applyFilter() {
        if (fileList == null) return;
        String query = filterInput == null ? "" : filterInput.getText().toString().trim().toLowerCase(java.util.Locale.ROOT);
        for (int i = 0; i < fileList.getChildCount(); i++) {
            View child = fileList.getChildAt(i);
            FileRow row = rows.get(i);
            child.setVisibility(query.isEmpty() || row.name.toLowerCase(java.util.Locale.ROOT).contains(query) ? View.VISIBLE : View.GONE);
        }
    }

    private void toggleVisibleSelection() {
        boolean allChecked = true;
        for (int i = 0; i < fileList.getChildCount(); i++) {
            View child = fileList.getChildAt(i);
            if (child.getVisibility() == View.VISIBLE && child instanceof CheckBox && !((CheckBox) child).isChecked()) allChecked = false;
        }
        for (int i = 0; i < fileList.getChildCount(); i++) {
            View child = fileList.getChildAt(i);
            if (child.getVisibility() == View.VISIBLE && child instanceof CheckBox) ((CheckBox) child).setChecked(!allChecked);
        }
    }

    private void startSelected() {
        ArrayList<Integer> selected = new ArrayList<>();
        for (Map.Entry<Integer, CheckBox> entry : checkBoxes.entrySet()) {
            if (entry.getValue().isChecked()) selected.add(entry.getKey());
        }
        if (selected.isEmpty()) {
            Toast.makeText(this, "Select at least one video file.", Toast.LENGTH_SHORT).show();
            return;
        }
        int[] indices = new int[selected.size()];
        for (int i = 0; i < selected.size(); i++) indices[i] = selected.get(i);
        Intent intent = new Intent(this, TorrentService.class);
        intent.setAction(TorrentService.ACTION_START_SELECTED);
        intent.putExtra(TorrentService.EXTRA_SELECTED_INDICES, indices);
        ContextCompat.startForegroundService(this, intent);
    }

    private void sendServiceAction(String action) {
        Intent intent = new Intent(this, TorrentService.class);
        intent.setAction(action);
        ContextCompat.startForegroundService(this, intent);
    }

    private void sendService(String action, String key, String value) {
        Intent intent = new Intent(this, TorrentService.class);
        intent.setAction(action);
        intent.putExtra(key, value);
        ContextCompat.startForegroundService(this, intent);
    }

    private LinearLayout card(LinearLayout root) {
        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(dp(14), dp(14), dp(14), dp(14));
        card.setBackground(roundRect(0xFF202235, dp(16)));
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-1, -2);
        params.topMargin = dp(12);
        root.addView(card, params);
        return card;
    }

    private TextView text(String value, int size, int color, boolean bold) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(size);
        view.setTextColor(color);
        if (bold) view.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        return view;
    }

    private Button button(String value, boolean primary) {
        Button button = new Button(this);
        button.setText(value);
        button.setTextSize(11);
        button.setAllCaps(false);
        button.setTextColor(Color.WHITE);
        button.setBackground(roundRect(primary ? 0xFF6D5DFB : 0xFF34364C, dp(11)));
        return button;
    }

    private GradientDrawable roundRect(int color, int radius) {
        GradientDrawable shape = new GradientDrawable();
        shape.setColor(color);
        shape.setCornerRadius(radius);
        return shape;
    }

    private LinearLayout.LayoutParams weightParams(float weight, int leftMargin, int height) {
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(0, height, weight);
        params.leftMargin = leftMargin;
        return params;
    }

    private int dp(int value) { return Math.round(value * getResources().getDisplayMetrics().density); }

    private String formatBytes(long bytes) {
        if (bytes >= 1024L * 1024L * 1024L) return String.format(java.util.Locale.US, "%.2f GB", bytes / (1024.0 * 1024.0 * 1024.0));
        if (bytes >= 1024L * 1024L) return String.format(java.util.Locale.US, "%.1f MB", bytes / (1024.0 * 1024.0));
        if (bytes >= 1024L) return String.format(java.util.Locale.US, "%.0f KB", bytes / 1024.0);
        return bytes + " B";
    }

    private String formatRate(long bytesPerSecond) {
        if (bytesPerSecond >= 1024L * 1024L) return String.format(java.util.Locale.US, "%.1f MB/s", bytesPerSecond / (1024.0 * 1024.0));
        if (bytesPerSecond >= 1024L) return String.format(java.util.Locale.US, "%.0f KB/s", bytesPerSecond / 1024.0);
        return bytesPerSecond + " B/s";
    }

    private static final class FileRow {
        final int index;
        final String name;
        final long size;
        FileRow(int index, String name, long size) { this.index = index; this.name = name; this.size = size; }
    }
}

// Nvidiator Android: raw audio for add-ons, behind NVDA's nvwave.WavePlayer.
// Each open player is an AudioTrack in streaming mode on the accessibility audio stream, so
// add-on sounds follow the screen reader's volume like NVDA's own sounds do.
// Part of Nvidiator Android, an unofficial experimental port of NVDA to Android.
// Not affiliated with NV Access. Covered by the GNU General Public License, version 2.
package com.irondonkey.nvidiator;

import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioTrack;

import java.util.HashMap;
import java.util.Map;

public final class PcmPlayer {
    private static final Map<Integer, AudioTrack> tracks = new HashMap<>();
    private static int nextHandle = 1;
    /** At most this many players at once, so a broken add-on cannot use up the audio system. */
    private static final int MAX_PLAYERS = 8;

    private PcmPlayer() {}

    /** Opens a player for 8 or 16 bit PCM, 1 or 2 channels. Returns its handle, or 0 when it cannot. */
    public static synchronized int open(int channels, int sampleRate, int bitsPerSample) {
        if (tracks.size() >= MAX_PLAYERS) return 0;
        if (channels < 1 || channels > 2 || sampleRate < 4000 || sampleRate > 192000) return 0;
        int encoding = bitsPerSample == 8 ? AudioFormat.ENCODING_PCM_8BIT
                : bitsPerSample == 32 ? AudioFormat.ENCODING_PCM_FLOAT : AudioFormat.ENCODING_PCM_16BIT;
        int mask = channels == 2 ? AudioFormat.CHANNEL_OUT_STEREO : AudioFormat.CHANNEL_OUT_MONO;
        try {
            int min = AudioTrack.getMinBufferSize(sampleRate, mask, encoding);
            if (min <= 0) return 0;
            AudioTrack t = new AudioTrack.Builder()
                    .setAudioAttributes(new AudioAttributes.Builder()
                            .setUsage(AudioAttributes.USAGE_ASSISTANCE_ACCESSIBILITY)
                            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                            .build())
                    .setAudioFormat(new AudioFormat.Builder()
                            .setEncoding(encoding)
                            .setSampleRate(sampleRate)
                            .setChannelMask(mask)
                            .build())
                    .setBufferSizeInBytes(Math.max(min * 2, 8192))
                    .setTransferMode(AudioTrack.MODE_STREAM)
                    .build();
            t.setVolume(Tones.volume);
            int h = nextHandle++;
            tracks.put(h, t);
            return h;
        } catch (Exception e) {
            return 0;
        }
    }

    private static synchronized AudioTrack get(int handle) { return tracks.get(handle); }

    /** Writes the samples and starts playing; blocks while the buffer is full, like NVDA's feed. */
    public static boolean feed(int handle, byte[] data) {
        AudioTrack t = get(handle);
        if (t == null || data == null) return false;
        try {
            if (t.getPlayState() != AudioTrack.PLAYSTATE_PLAYING) t.play();
            int off = 0;
            while (off < data.length) {
                int n = t.write(data, off, data.length - off);
                if (n <= 0) return false;
                off += n;
            }
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    public static void stop(int handle) {
        AudioTrack t = get(handle);
        if (t == null) return;
        try { t.pause(); t.flush(); } catch (Exception ignored) {}
    }

    public static void setVolume(int handle, float volume) {
        AudioTrack t = get(handle);
        if (t == null) return;
        try { t.setVolume(Math.max(0f, Math.min(1f, volume)) * Tones.volume); } catch (Exception ignored) {}
    }

    public static synchronized void close(int handle) {
        AudioTrack t = tracks.remove(handle);
        if (t == null) return;
        try { t.stop(); } catch (Exception ignored) {}
        t.release();
    }

    /** Closes every player; used when the add-on system restarts or the screen reader stops. */
    public static synchronized void closeAll() {
        for (AudioTrack t : tracks.values()) {
            try { t.stop(); } catch (Exception ignored) {}
            t.release();
        }
        tracks.clear();
    }
}

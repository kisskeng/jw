package com.jw.blockarena;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.opengl.GLES20;
import android.opengl.GLUtils;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Decodes pictures on a background thread, so the drawing never waits for them. */
final class Textures implements Scene.Loader {
    private static final class Job {
        Bitmap image;
        boolean failed;
        boolean dropped;
    }

    private final Context context;
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private final Map<String, Job> jobs = new HashMap<>();       // guarded by itself

    Textures(Context context) {
        this.context = context;
    }

    @Override
    public void request(String name) {
        Job job = new Job();
        synchronized (jobs) {
            if (jobs.containsKey(name)) return;
            jobs.put(name, job);
        }
        worker.execute(() -> decode(name, job));
    }

    private void decode(String name, Job job) {
        synchronized (jobs) {
            if (job.dropped) return;
        }
        Bitmap image = null;
        try (InputStream in = context.getAssets().open(name)) {
            image = BitmapFactory.decodeStream(in);
        } catch (IOException | OutOfMemoryError e) {
            android.util.Log.w("BlockArena", name, e);
        }
        synchronized (jobs) {
            job.failed = image == null;
            if (!job.dropped) job.image = image;
            else if (image != null) image.recycle();
        }
    }

    @Override
    public int take(String name) {
        Bitmap image;
        synchronized (jobs) {
            Job job = jobs.get(name);
            if (job == null || (job.image == null && !job.failed)) return 0;
            jobs.remove(name);
            if (job.failed) throw new IllegalStateException("cannot decode " + name);
            image = job.image;
        }
        int[] id = new int[1];
        GLES20.glGenTextures(1, id, 0);
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, id[0]);
        GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_MIN_FILTER, GLES20.GL_LINEAR);
        GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_MAG_FILTER, GLES20.GL_LINEAR);
        GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_WRAP_S, GLES20.GL_CLAMP_TO_EDGE);
        GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_WRAP_T, GLES20.GL_CLAMP_TO_EDGE);
        GLUtils.texImage2D(GLES20.GL_TEXTURE_2D, 0, image, 0);
        image.recycle();
        return id[0];
    }

    @Override
    public void drop(String name) {
        synchronized (jobs) {
            forget(jobs.remove(name));
        }
    }

    void dropAll() {
        synchronized (jobs) {
            for (Job job : jobs.values()) forget(job);
            jobs.clear();
        }
    }

    void close() {
        dropAll();
        worker.shutdown();
    }

    private static void forget(Job job) {
        if (job == null) return;
        job.dropped = true;
        if (job.image != null) job.image.recycle();
        job.image = null;
    }

    @Override
    public ByteBuffer bytes(String name) {
        try (InputStream in = context.getAssets().open(name)) {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] part = new byte[65536];
            for (int n; (n = in.read(part)) > 0; ) out.write(part, 0, n);
            return ByteBuffer.wrap(out.toByteArray());
        } catch (IOException e) {
            throw new IllegalStateException(name, e);
        }
    }
}

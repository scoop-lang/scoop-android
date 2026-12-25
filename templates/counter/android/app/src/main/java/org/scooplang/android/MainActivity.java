package org.scooplang.android;

import static android.view.ViewGroup.LayoutParams.WRAP_CONTENT;

import android.app.Activity;
import android.os.Bundle;
import android.view.Gravity;
import android.view.WindowInsets;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

public final class MainActivity extends Activity {
    static { System.loadLibrary("scoop_bridge"); }

    private static native int count(int delta);

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setGravity(Gravity.CENTER);
        page.setOnApplyWindowInsetsListener((view, insets) -> {
            android.graphics.Insets safe = insets.getInsets(
                WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
            view.setPadding(safe.left, safe.top, safe.right, safe.bottom);
            return insets;
        });

        TextView title = new TextView(this);
        title.setText("Scoop · Android");
        title.setTextSize(18);
        page.addView(title, WRAP_CONTENT, WRAP_CONTENT);

        TextView value = new TextView(this);
        value.setTextSize(42);
        value.setText(Integer.toString(count(0)));
        page.addView(value, WRAP_CONTENT, WRAP_CONTENT);

        Button increment = new Button(this);
        increment.setText("Increment");
        increment.setAllCaps(false);
        increment.setOnClickListener(view -> value.setText(Integer.toString(count(1))));
        page.addView(increment, WRAP_CONTENT, WRAP_CONTENT);
        setContentView(page);
    }
}

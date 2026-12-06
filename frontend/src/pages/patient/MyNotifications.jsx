export default function MyNotifications() {
  return (
    <div className="max-w-2xl mx-auto px-6 py-10">
      <div className="mb-7">
        <h1 className="font-serif font-semibold text-2xl text-ink mb-2">Track my notifications</h1>
        <p className="text-ink-faded text-sm">
          Notification history is temporarily unavailable. Phone-number-only lookup has been disabled
          because it does not verify that the person requesting the records owns that number.
        </p>
      </div>
      <div className="border border-line rounded-xl p-6 text-sm text-ink-faded">
        This feature can be restored after adding a one-time verification step.
      </div>
    </div>
  );
}

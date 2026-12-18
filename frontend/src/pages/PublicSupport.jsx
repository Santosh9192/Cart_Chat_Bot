import { useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, CheckCircle2, LifeBuoy, Send } from "lucide-react";
import api, { errorMessage } from "../api.js";

export default function PublicSupport() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [orderId, setOrderId] = useState("");
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [website, setWebsite] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const { data } = await api.post("/public/tickets", {
        subject,
        body,
        customer_name: name.trim() || null,
        customer_email: email.trim(),
        order_id: orderId.trim() || null,
        website,
      });
      setResult(data);
      setSubject("");
      setBody("");
      setOrderId("");
      setWebsite("");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 px-4 py-10">
      <div className="mx-auto max-w-xl">
        <div className="flex items-center gap-2 text-lg font-semibold text-slate-900">
          <LifeBuoy className="h-5 w-5 text-indigo-600" />
          BrightCart Customer Support
        </div>
        <p className="mt-1 text-sm text-slate-600">
          Tell us your problem. Our AI writes a reply from our policies and your order details. A support agent checks it before it is sent to your email.
        </p>

        <section className="mt-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block">
                <span className="text-sm font-medium text-slate-700">Your name (optional)</span>
                <input
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  maxLength={100}
                  placeholder="For example: Asha Rao"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
                />
              </label>
              <label className="block">
                <span className="text-sm font-medium text-slate-700">Email</span>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  maxLength={200}
                  placeholder="you@example.com"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
                />
              </label>
            </div>
            <label className="block">
              <span className="text-sm font-medium text-slate-700">Order number (optional)</span>
              <input
                value={orderId}
                onChange={(e) => setOrderId(e.target.value)}
                maxLength={40}
                placeholder="For example: BC-1001"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
              />
              <span className="mt-1 block text-xs text-slate-500">
                Add your order number to help us find your order faster. We check that it matches your email.
              </span>
            </label>
            <label className="block">
              <span className="text-sm font-medium text-slate-700">Subject</span>
              <input
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                required
                minLength={2}
                maxLength={200}
                placeholder="For example: Refund not received"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
              />
            </label>
            <label className="block">
              <span className="text-sm font-medium text-slate-700">Message</span>
              <textarea
                value={body}
                onChange={(e) => setBody(e.target.value)}
                required
                minLength={2}
                maxLength={4000}
                rows={5}
                placeholder="Describe your problem..."
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
              />
            </label>
            {/* Hidden from people. Bots fill this field. */}
            <label className="hidden" aria-hidden="true">
              Website
              <input
                tabIndex={-1}
                autoComplete="off"
                value={website}
                onChange={(e) => setWebsite(e.target.value)}
              />
            </label>
            {error && (
              <div className="flex items-start gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              <Send className="h-4 w-4" />
              {loading ? "Sending..." : "Send message"}
            </button>
          </form>

          {result && (
            <div className="mt-4 flex items-start gap-2 rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
              <span>
                Thank you. Your ticket number is #{result.id}. A support agent will check the reply and email you.
                {result.order_verified
                  ? " Your order is verified."
                  : " If you gave an order number, we could not match it with this email. Our agent may ask you for more details."}
              </span>
            </div>
          )}
        </section>

        <p className="mt-4 text-center text-xs text-slate-500">
          Support agent?{" "}
          <Link to="/login" className="font-medium text-indigo-600 hover:underline">
            Sign in here
          </Link>
        </p>
      </div>
    </div>
  );
}

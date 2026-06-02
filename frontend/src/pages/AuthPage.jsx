import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../store/auth";
import { Button, Card, Field } from "../components/ui";

export default function AuthPage({ register = false }) {
  const navigate = useNavigate();
  const submitAuth = useAuth((state) => (register ? state.register : state.login));
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const values = Object.fromEntries(new FormData(event.currentTarget));
    if (register) values.timezone = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
    try {
      await submitAuth(values);
      navigate("/dashboard");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <Card className="w-full max-w-md">
        <p className="text-xs font-bold uppercase tracking-[0.3em] text-sky-600">ScheduleFlow</p>
        <h1 className="mt-3 text-3xl font-bold">{register ? "Create your account" : "Welcome back"}</h1>
        <p className="mt-2 text-sm text-slate-500">
          {register ? "Start your private planning workspace." : "Your schedule is ready when you are."}
        </p>
        <form className="mt-6 grid gap-4" onSubmit={submit}>
          {register && (
            <Field label="Name">
              <input name="name" required />
            </Field>
          )}
          <Field label="Email">
            <input name="email" required type="email" />
          </Field>
          <Field label="Password">
            <input minLength="8" name="password" required type="password" />
          </Field>
          {error && <p className="rounded-xl bg-rose-50 p-3 text-sm text-rose-700">{error}</p>}
          <Button disabled={busy} type="submit">{busy ? "Please wait..." : register ? "Register" : "Log in"}</Button>
        </form>
        <p className="mt-5 text-sm text-slate-500">
          {register ? "Already registered?" : "New to ScheduleFlow?"}{" "}
          <Link className="font-bold text-sky-700" to={register ? "/login" : "/register"}>
            {register ? "Log in" : "Create an account"}
          </Link>
        </p>
      </Card>
    </div>
  );
}



import Assistant from "./Assistant.jsx";

export default function Home(props) {
  return (
    <section className="mx-auto w-full">
      <h1 className="mb-7 text-center text-2xl font-medium tracking-tight text-[#485696] sm:text-3xl">
        {props.t.tag}
      </h1>

      <Assistant {...props} />
    </section>
  );
}

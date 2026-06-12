import { useState, useMemo, useCallback, useEffect, useRef } from "react";
import type { CombinedMCCEntry, CombinedMCCData } from "./types";
import { Highlight, themes } from "prism-react-renderer";
import "./App.css";

function entryMatchesQuery(
    entry: CombinedMCCEntry,
    query: string,
): { matches: boolean; priority: number } {
    const q = query.toLowerCase();
    const name = entry.description.toLowerCase();
    const code = entry.code;

    if (code.startsWith(q)) return { matches: true, priority: 0 };
    if (name === q) return { matches: true, priority: 1 };
    if (name.includes(q)) return { matches: true, priority: 2 };
    if (entry.required_abbreviations.some((a) => a.abbreviation.toLowerCase().includes(q)))
        return { matches: true, priority: 3 };
    if (entry.payment_brands.some((b) => b.toLowerCase() === q))
        return { matches: true, priority: 4 };
    if (entry.merchant_label?.toLowerCase().includes(q))
        return { matches: true, priority: 5 };
    if (entry.visa_description?.toLowerCase().includes(q))
        return { matches: true, priority: 6 };
    if (entry.included_sectors.some((s) => s.toLowerCase().includes(q)))
        return { matches: true, priority: 7 };
    return { matches: false, priority: -1 };
}

function CodeTile({
    entry,
    onClick,
}: {
    entry: CombinedMCCEntry;
    onClick: () => void;
}) {
    const hasAbbreviations = entry.required_abbreviations.length > 0;

    return (
        <div
            className={`tile ${hasAbbreviations ? "tile--airline" : "tile--category"}`}
            onClick={onClick}
        >
            <div className="tile__header">
                <span className="tile__code">{entry.code}</span>
                {entry.payment_brands.length > 0 && (
                    <span className="tile__badge">
                        {entry.payment_brands.join(", ")}
                    </span>
                )}
            </div>
            <div className="tile__name">{entry.description}</div>
            {hasAbbreviations && (
                <div className="tile__preview">
                    {entry.required_abbreviations
                        .map((a) => a.abbreviation)
                        .join(", ")}
                </div>
            )}
        </div>
    );
}

function Modal({ entry, onClose }: { entry: CombinedMCCEntry; onClose: () => void }) {
    const [showJson, setShowJson] = useState(false);
    const dialogRef = useRef<HTMLDialogElement>(null);
    const hasAbbreviations = entry.required_abbreviations.length > 0;
    const hasVisaDescription = !!entry.visa_description;
    const hasIncludedSectors = entry.included_sectors.length > 0;
    const hasSimilarMerchants = entry.similar_merchants.length > 0;

    useEffect(() => {
        dialogRef.current?.showModal();
    }, []);

    const handleClose = () => {
        dialogRef.current?.close();
        window.history.pushState(null, "", window.location.pathname);
        onClose();
    };

    return (
        <dialog className="modal-overlay" ref={dialogRef} onClose={handleClose}>
            <div className="modal">
                <div className="modal__header">
                    <div>
                        <span className="modal__code">{entry.code}</span>
                        {entry.payment_brands.length > 0 && (
                            <span className="modal__badge modal__badge--cat">
                                {entry.payment_brands.join(", ")}
                            </span>
                        )}
                    </div>
                    <button className="modal__close" onClick={handleClose}>
                        &times;
                    </button>
                </div>

                <h2 className="modal__title">{entry.description}</h2>

                <div className="modal__toggle">
                    <button
                        className={`modal__toggle-btn ${!showJson ? "modal__toggle-btn--active" : ""}`}
                        onClick={() => setShowJson(false)}
                    >
                        Details
                    </button>
                    <button
                        className={`modal__toggle-btn ${showJson ? "modal__toggle-btn--active" : ""}`}
                        onClick={() => setShowJson(true)}
                    >
                        JSON
                    </button>
                </div>

                <div className="modal__body">
                    {showJson ? (
                        <Highlight
                            theme={themes.nightOwl}
                            code={JSON.stringify(entry, null, 2)}
                            language="json"
                        >
                            {({
                                style,
                                tokens,
                                getLineProps,
                                getTokenProps,
                            }) => (
                                <pre className="modal__json" style={style}>
                                    {tokens.map((line, i) => (
                                        <div
                                            key={i}
                                            {...getLineProps({ line })}
                                        >
                                            {line.map((token, key) => (
                                                <span
                                                    key={key}
                                                    {...getTokenProps({
                                                        token,
                                                    })}
                                                />
                                            ))}
                                        </div>
                                    ))}
                                </pre>
                            )}
                        </Highlight>
                    ) : (
                        <>
                            {entry.merchant_label && (
                                <div className="modal__section">
                                    <strong>Merchant Label</strong>
                                    <p>{entry.merchant_label}</p>
                                </div>
                            )}
                            {hasVisaDescription && (
                                <div className="modal__section">
                                    <strong>Visa Description</strong>
                                    <p>{entry.visa_description}</p>
                                </div>
                            )}
                            {entry.payment_brands.length > 0 && (
                                <div className="modal__section">
                                    <strong>Payment Brands</strong>
                                    <div className="modal__brands">
                                        {entry.payment_brands.map((brand) => (
                                            <span
                                                key={brand}
                                                className="modal__brand-tag"
                                            >
                                                {brand}
                                            </span>
                                        ))}
                                    </div>
                                </div>
                            )}
                            {hasAbbreviations && (
                                <div className="modal__section">
                                    <strong>Required Abbreviations</strong>
                                    <table className="modal__abbrev-table">
                                        <thead>
                                            <tr>
                                                <th>Abbreviation</th>
                                                <th>Brand</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {entry.required_abbreviations.map(
                                                (a, i) => (
                                                    <tr key={i}>
                                                        <td>
                                                            {a.abbreviation}
                                                        </td>
                                                        <td>
                                                            {a.payment_brand ??
                                                                "All"}
                                                        </td>
                                                    </tr>
                                                ),
                                            )}
                                        </tbody>
                                    </table>
                                </div>
                            )}
                            {hasIncludedSectors && (
                                <div className="modal__section">
                                    <strong>Included Sectors</strong>
                                    <ul>
                                        {entry.included_sectors.map((s, i) => (
                                            <li key={i}>{s}</li>
                                        ))}
                                    </ul>
                                </div>
                            )}
                            {hasSimilarMerchants && (
                                <div className="modal__section">
                                    <strong>Similar Merchants</strong>
                                    <ul>
                                        {entry.similar_merchants.map((m, i) => (
                                            <li key={i}>
                                                <strong>{m.code}</strong> — {m.description}
                                            </li>
                                        ))}
                                    </ul>
                                </div>
                            )}
                        </>
                    )}
                </div>
            </div>
        </dialog>
    );
}

function UrlBox() {
    const [copied, setCopied] = useState(false);
    const url = `${window.location.origin}${import.meta.env.BASE_URL}mcc-codes.json`;

    const handleCopy = () => {
        navigator.clipboard.writeText(url).then(() => {
            setCopied(true);
            setTimeout(() => setCopied(false), 2000);
        });
    };

    return (
        <div className="url-box">
            <code className="url-box__url">{url}</code>
            <button className="url-box__copy" onClick={handleCopy}>
                {copied ? "Copied" : "Copy"}
            </button>
        </div>
    );
}

export default function App() {
    const [data, setData] = useState<CombinedMCCData | null>(null);
    const [error, setError] = useState<string | null>(null);
    const [query, setQuery] = useState("");
    const [selected, setSelected] = useState<CombinedMCCEntry | null>(null);

    const selectEntry = useCallback((entry: CombinedMCCEntry | null) => {
        setSelected(entry);
        if (entry) {
            window.history.pushState(null, "", `#${entry.code}`);
        } else {
            window.history.pushState(null, "", window.location.pathname);
        }
    }, []);

    if (!data && !error) {
        fetch(`${import.meta.env.BASE_URL}mcc-codes.json`)
            .then((r) => {
                if (!r.ok) throw new Error(`HTTP ${r.status}`);
                return r.json();
            })
            .then((d: CombinedMCCData) => {
                setData(d);
                const hash = window.location.hash.slice(1);
                if (hash && d.entries[hash]) {
                    setSelected(d.entries[hash]);
                }
            })
            .catch((e) => setError(e.message));
    }

    useEffect(() => {
        const onHashChange = () => {
            if (!data) return;
            const hash = window.location.hash.slice(1);
            if (hash && data.entries[hash]) {
                setSelected(data.entries[hash]);
            } else {
                setSelected(null);
            }
        };
        window.addEventListener("hashchange", onHashChange);
        return () => window.removeEventListener("hashchange", onHashChange);
    }, [data]);

    const filtered = useMemo(() => {
        if (!data) return [];
        const allEntries = Object.values(data.entries).sort(
            (a, b) => parseInt(a.code, 10) - parseInt(b.code, 10),
        );
        if (!query.trim()) return allEntries;
        const results = allEntries
            .map((entry) => ({
                entry,
                ...entryMatchesQuery(entry, query.trim()),
            }))
            .filter((r) => r.matches)
            .sort((a, b) => a.priority - b.priority)
            .map((r) => r.entry);
        return results;
    }, [data, query]);

    const handleSearch = useCallback(
        (e: React.ChangeEvent<HTMLInputElement>) => setQuery(e.target.value),
        [],
    );

    return (
        <div className="app">
            <a
                className="github-corner"
                href="https://github.com/MatthewScholefield/visa-mcc-codes"
                target="_blank"
                rel="noreferrer"
                aria-label="View source on GitHub"
            >
                <svg width="80" height="80" viewBox="0 0 250 250" aria-hidden="true">
                    <path d="M0,0 L115,115 L130,115 L142,142 L250,250 L250,0 Z" />
                    <path
                        d="M128.3,109.0 C113.8,99.7 119.0,89.6 119.0,89.6 C122.0,82.7 120.5,78.6 120.5,78.6 C119.2,72.0 123.4,76.3 123.4,76.3 C127.3,80.9 125.5,87.3 125.5,87.3 C122.9,97.6 130.6,101.9 134.4,103.2"
                        fill="currentColor"
                        style={{ transformOrigin: "130px 106px" }}
                        className="octo-arm"
                    />
                    <path
                        d="M115.0,115.0 C114.9,115.1 118.7,116.5 119.8,115.4 L133.7,101.6 C136.9,99.2 139.9,98.4 142.2,98.6 C133.8,88.0 127.5,74.4 143.8,58.0 C148.5,53.4 154.0,51.2 159.7,51.0 C160.3,49.4 163.2,43.6 171.4,40.1 C171.4,40.1 176.1,42.5 178.8,56.2 C183.1,58.6 187.2,61.8 190.9,65.4 C194.5,69.0 197.7,73.2 200.1,77.6 C213.8,80.2 216.3,84.9 216.3,84.9 C212.8,93.1 206.9,96.0 205.4,96.6 C205.1,102.4 203.0,107.8 198.3,112.5 C181.9,128.9 168.3,122.5 157.7,114.1 C157.9,116.9 157.0,119.2 154.6,122.2 L140.1,136.7 C139.0,137.8 142.4,141.4 141.8,141.2 Z"
                        fill="currentColor"
                        className="octo-body"
                    />
                </svg>
            </a>
            <header className="hero">
                <div className="hero__inner">
                    <h1 className="hero__title">MCC Codes</h1>
                    <p className="hero__subtitle">
                        A structured dataset of{" "}
                        <strong>
                            {data ? Object.keys(data.entries).length : "900+"}
                        </strong>{" "}
                        Merchant Category Codes parsed from the{" "}
                        <a
                            href="https://www.citibank.com/tts/solutions/commercial-cards/assets/docs/govt/Merchant-Category-Codes.pdf"
                            target="_blank"
                            rel="noreferrer"
                        >
                            CitiBank Merchant Category Codes
                        </a>{" "}
                        and{" "}
                        <a
                            href="https://usa.visa.com/content/dam/VCOM/download/merchants/visa-merchant-data-standards-manual.pdf"
                            target="_blank"
                            rel="noreferrer"
                        >
                            Visa Merchant Data Standards
                        </a>{" "}
                        references.
                    </p>
                    <div className="hero__actions">
                        <a
                            className="btn btn--primary"
                            href={`${import.meta.env.BASE_URL}mcc-codes.json`}
                            download
                        >
                            Download
                        </a>
                        <UrlBox />
                    </div>
                </div>
            </header>

            <main className="main">
                <section className="search-section">
                    <input
                        className="search-input"
                        type="text"
                        placeholder="Search by code, name, abbreviation, or brand..."
                        value={query}
                        onChange={handleSearch}
                    />
                    <p className="search-count">
                        {filtered.length}{" "}
                        {filtered.length === 1 ? "code" : "codes"} found
                    </p>
                </section>

                {error && <p className="error">Failed to load data: {error}</p>}

                {!error && !data && <p className="loading">Loading codes...</p>}

                {data && (
                    <section className="tiles">
                        {filtered.map((entry) => (
                            <CodeTile
                                key={entry.code}
                                entry={entry}
                                onClick={() => selectEntry(entry)}
                            />
                        ))}
                    </section>
                )}

                {selected && (
                    <Modal entry={selected} onClose={() => selectEntry(null)} />
                )}
            </main>

            <footer className="footer">
                <p>
                    Data sourced from the{" "}
                    <a
                        href="https://www.citibank.com/tts/solutions/commercial-cards/assets/docs/govt/Merchant-Category-Codes.pdf"
                        target="_blank"
                        rel="noreferrer"
                    >
                        CitiBank Merchant Category Codes
                    </a>{" "}
                    and{" "}
                    <a
                        href="https://usa.visa.com/content/dam/VCOM/download/merchants/visa-merchant-data-standards-manual.pdf"
                        target="_blank"
                        rel="noreferrer"
                    >
                        Visa Merchant Data Standards
                    </a>{" "}
                    references. Not affiliated with CitiBank or Visa. Source on{" "}
                    <a
                        href="https://github.com/MatthewScholefield/visa-mcc-codes"
                        target="blank"
                        rel="noreferrer"
                    >
                        GitHub
                    </a>.
                </p>
            </footer>
        </div>
    );
}

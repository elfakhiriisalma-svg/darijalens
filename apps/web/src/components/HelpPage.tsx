/** Aide : mode d'emploi, confidentialité, limites des modèles, à propos du projet. */
export function HelpPage() {
  return (
    <div className="help">
      <section className="dash-section">
        <h1>Aide et confidentialité</h1>
        <p className="dash-intro">
          DarijaLens analyse des textes écrits en darija : en lettres arabes, en
          arabizi (3jebni) ou en mélange des deux.
        </p>
      </section>

      <section className="dash-section" id="usage">
        <h2>Comment utiliser l'application</h2>
        <ol className="help-steps">
          <li>
            <strong>Analyse.</strong> Collez un texte puis cliquez sur «
            Analyser » (ou Ctrl+Entrée). Vous voyez le sentiment (positif,
            négatif, doute), le langage offensant, et les mots qui ont pesé dans
            la décision.
          </li>
          <li>
            <strong>Texte mixte.</strong> Si le texte contient des virgules, des
            points ou « walakin », chaque partie est jugée à part. Le verdict
            global devient « Mitigé » quand une partie est positive et une autre
            négative.
          </li>
          <li>
            <strong>Traduction.</strong> Choisissez les langues (français,
            anglais, darija en lettres arabes, arabe standard) puis cliquez sur
            « Traduire ». Elle se lance à part, car elle est plus lente.
          </li>
          <li>
            <strong>Historique.</strong> Chaque analyse est enregistrée. Vous
            pouvez la chercher, la supprimer ou tout effacer.
          </li>
          <li>
            <strong>Tableau de bord.</strong> Il résume vos analyses :
            répartition des sentiments, du langage offensant, des écritures et
            évolution par jour.
          </li>
          <li>
            <strong>Profil.</strong> Cliquez sur votre nom en haut pour changer
            votre nom, votre photo ou votre mot de passe, ou pour supprimer
            votre compte.
          </li>
        </ol>
      </section>

      <section className="dash-section" id="privacy">
        <h2>Confidentialité</h2>
        <ul className="help-list">
          <li>
            <strong>Ce qui est gardé :</strong> votre e-mail, votre nom, votre
            mot de passe (sous forme chiffrée, jamais en clair), votre photo si
            vous en ajoutez une, et le texte complet de chaque analyse avec ses
            résultats.
          </li>
          <li>
            <strong>Qui peut le voir :</strong> vous, et l'administrateur de
            l'application. L'administrateur peut lire les textes, les masquer ou
            les supprimer, et bloquer un compte dont une grande part des textes
            est offensante.
          </li>
          <li>
            <strong>Ne mettez pas de données personnelles</strong> dans les
            textes (numéro de téléphone, adresse, pièce d'identité, mot de
            passe).
          </li>
          <li>
            <strong>
              Vos textes ne quittent pas le serveur de l'application.
            </strong>{" "}
            Ils ne sont pas envoyés à un service extérieur et ne servent pas à
            entraîner les modèles.
          </li>
          <li>
            <strong>Supprimer :</strong> depuis « Historique » vous effacez vos
            textes ; depuis votre profil vous supprimez votre compte et tout son
            historique.
          </li>
        </ul>
      </section>

      <section className="dash-section" id="limits">
        <h2>Limites des modèles</h2>
        <ul className="help-list">
          <li>
            Un modèle se trompe parfois : le résultat est une aide à la lecture,
            pas une vérité.
          </li>
          <li>
            Le texte en arabizi est traité par un modèle plus précis
            (DarijaBERT). Le texte en lettres arabes ou mixte utilise un modèle
            plus simple, moins fiable.
          </li>
          <li>
            Les négations (« ماشي » ou « ma… ch » suivi d'un adjectif) sont
            parfois mal comprises.
          </li>
          <li>
            Un texte qui mélange le bien et le mal n'a qu'un verdict global,
            d'où le détail par partie quand le texte est ponctué.
          </li>
          <li>
            Un texte offensant est toujours classé négatif pour le sentiment :
            c'est une règle ajoutée par-dessus les modèles.
          </li>
          <li>
            L'orthographe de la darija varie beaucoup : une écriture
            inhabituelle peut troubler le modèle.
          </li>
          <li>
            La traduction est automatique : relisez-la avant de l'utiliser.
          </li>
        </ul>
      </section>

      <section className="dash-section" id="about">
        <h2>À propos du projet</h2>
        <p className="dash-intro">
          DarijaLens est un projet de traitement automatique du langage, réalisé
          par une équipe d'étudiantes et d'étudiants. Il combine un modèle
          classique (TF-IDF) et DarijaBERT, affiné sur des commentaires en
          darija, avec une API FastAPI et une interface React.
        </p>
      </section>
    </div>
  );
}

// Interview page: join the LiveKit room, play the interviewer, and say what is happening.
const { Room, RoomEvent, createLocalAudioTrack } = LivekitClient;
const call = document.getElementById("call");
const status = document.getElementById("call-status");
const hint = document.getElementById("call-hint");
const startButton = document.getElementById("call-start");
const endButton = document.getElementById("call-end");

const AGENT_STATES = {
  listening: "Listening to you",
  thinking: "Thinking",
  speaking: "Interviewer speaking",
};
const room = new Room();
let noAnswer;

function show(message, detail = "") {
  status.textContent = message;
  hint.textContent = detail;
}

async function start() {
  startButton.hidden = true;
  show("Connecting…");
  let microphone;
  try {
    // The microphone comes first, so that a refusal does not use up the interview.
    microphone = await createLocalAudioTrack();
  } catch {
    startButton.hidden = false;
    show("We can't hear you.", "Allow the microphone for this page in your browser, then try again.");
    return;
  }
  try {
    await room.connect(call.dataset.url, call.dataset.token);
  } catch {
    microphone.stop();
    show("Couldn't connect.", "Check your internet connection, then reload this page.");
    return;
  }
  room.on(RoomEvent.Disconnected, finish);
  endButton.hidden = false;
  noAnswer = setTimeout(() => {
    show("The interviewer isn't answering.", "Check that the voice agent is running (manage.py interviewer) and shows no errors.");
  }, 20000);
  await room.localParticipant.publishTrack(microphone).catch(() => room.disconnect());
}

// The voice agent saves the interview after the call ends. Once it has, this page's address
// redirects, and the interview can be graded.
async function finish() {
  clearTimeout(noAnswer);
  endButton.hidden = true;
  show("Saving your interview…");
  for (let tries = 0; tries < 20; tries += 1) {
    const response = await fetch(location.href).catch(() => null);
    if (response?.redirected) {
      show("Grading your interview…");
      document.getElementById("grade-form").submit();
      return;
    }
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
  show("The interview wasn't saved.", "Go back to the plan to start another one.");
}

room.on(RoomEvent.TrackSubscribed, (track) => call.append(track.attach()));
room.on(RoomEvent.ParticipantAttributesChanged, (changed) => {
  const state = changed["lk.agent.state"];
  if (!(state in AGENT_STATES)) return;
  if (state === "speaking") clearTimeout(noAnswer); // it can join and still fail to speak
  show(AGENT_STATES[state]);
});
startButton.addEventListener("click", start);
endButton.addEventListener("click", () => room.disconnect());

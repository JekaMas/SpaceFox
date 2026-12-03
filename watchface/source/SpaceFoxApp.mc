import Toybox.Application;
import Toybox.Lang;
import Toybox.WatchUi;
import Toybox.Background;
import Toybox.System;
import Toybox.Time;
import Toybox.Timer;

(:background)
class SpaceFoxApp extends Application.AppBase {
    var view as SpaceFoxView or Null;
    var feed as NativeCache or Null=null;var trustedToken as Number or Long or Null=null;var failedToken as Number or Long or Null=null;var failedAt as Long or Null=null;
    function initialize(){AppBase.initialize();view=null;}
    // Default ports preserve Garmin behavior; event tests override them before
    // application startup so time, source, scheduling and storage are fake.
    (:typecheck(disableBackgroundCheck)) function createView() as SpaceFoxView {return new SpaceFoxView(new WatchClock(),new ScheduleState(null,"empty"));}
    (:typecheck(disableBackgroundCheck)) function feedUrl() as String {return configuredFeedUrl();}
    (:typecheck(disableBackgroundCheck)) function createCache(url as String) as NativeCache {return new NativeCache(url,null);}
    (:typecheck(disableBackgroundCheck)) function createForegroundTransfer(url as String,adapter as Object or Null) as NativeTransfer {return new NativeTransfer(url,adapter);}
    (:typecheck(disableBackgroundCheck)) function currentUtc() as Long {return Time.now().value().toLong();}
    (:typecheck(disableBackgroundCheck)) function currentDisplayMode() as System.DisplayMode {return System.getDisplayMode();}
    (:typecheck(disableBackgroundCheck)) function armForeground(transfer as NativeTransfer,now as Long) as Void {armFeed(transfer,now);}
    (:typecheck(disableBackgroundCheck)) function syncForegroundReminders(store as Object,now as Long) as Void {LaunchReminder.syncEnable(store,now);}
    (:typecheck(disableBackgroundCheck)) function requestForegroundFrame() as Void {try{WatchUi.requestUpdate();}catch(e){}}
    (:typecheck(disableBackgroundCheck)) function traceMessage(message as String) as Void {try{System.println(message);}catch(e){}}
    (:typecheck(disableBackgroundCheck)) function initialSettings() as SceneSettings {return new SceneSettings(null).load();}
    (:typecheck(disableBackgroundCheck))
    function observeCurrentDisplay() as Boolean {
        var current=view;if(current==null){return false;}
        try{current.syncDisplayMode(currentDisplayMode());return true;}catch(e){return false;}
    }
    (:typecheck(disableBackgroundCheck))
    function getInitialView() as [Views] or [Views, InputDelegates] {
        return NativeForegroundApp.initial(self);
    }

    (:typecheck(disableBackgroundCheck))
    function getSettingsView() as [Views] or [Views, InputDelegates] or Null {try{if(view!=null){view.releaseForSettings();}return SettingsMenu.root(self);}catch(e){requestForegroundFrame();return null;}}

    // This is the application-owner boundary, not an ordinary hide or settings
    // transition. Break the app/view Method cycle and cancel owned callbacks.
    (:typecheck(disableBackgroundCheck))
    function onStop(state as Dictionary or Null) as Void {
        // Revoke application ownership before teardown can call external code.
        var current=view;view=null;feed=null;
        if(current!=null){
            current.pendingLoader=null;
            try{current.onHide();}catch(e){traceMessage("SF_FG stop_cleanup_error");}
        }
        NativeImmutableChecksum.release();
    }
    function getServiceDelegate() as [System.ServiceDelegate] {return [new FeedService()];}
    (:typecheck(disableBackgroundCheck))
    function onBackgroundData(data as Application.PersistableType) as Void {
        traceMessage("SF_FG background_delivery");
        var displayObserved=observeCurrentDisplay();
        if(data instanceof Dictionary&&data.hasKey("volatileSnapshot")){
            try{NativeForegroundApp.receiveVolatile(self,data,displayObserved);}catch(e){traceMessage("SF_FG volatile_rejected");}
            return;
        }
        var current=view;if(!displayObserved||current==null||!current.displayPermitsFrame()){return;}
        // A notification carries no source identity. Consult the current
        // source pointer and the same admission policy used when reopening.
        if(feed!=null){try{var bound=feed as NativeCache;var marker=new NativeTrustedStore(bound.store,bound.base).marker();
            if(!(marker instanceof Dictionary)||!(marker["base"] instanceof String)||!(marker["base"] as String).equals(bound.base as String)){return;}
            if(!NativeForegroundApp.shouldAdmit(self,marker,currentUtc())){return;}
        }catch(e){return;}}
        if(current.canAcceptBackground()){try{reloadFeed();}catch(e){current.feedReloadFailed();}}if(current.displayPermitsFrame()){requestForegroundFrame();}
    }
    (:typecheck(disableBackgroundCheck))
    function reloadFeed() as Void {performReload();}
    (:typecheck(false)) function performReload() as Void {NativeForegroundApp.reload(self);}
    (:typecheck(disableBackgroundCheck))
    function onDisplayModeChanged() as Void {
        if(!observeCurrentDisplay()){return;}
        var current=view;if(current==null){return;}
        if(current.canForegroundWork()){current.prepareVisual();}
    }
    (:typecheck(disableBackgroundCheck))
    function onSettingsChanged() as Void {try{var now=currentUtc();var reminderTransfer=createForegroundTransfer(feedUrl(),null);NativeForegroundApp.bindSource(self,reminderTransfer.base);reminderTransfer.load();syncForegroundReminders(reminderTransfer.store as Object,now);armForeground(reminderTransfer,now);}catch(e){}var displayObserved=observeCurrentDisplay();var current=view;if(current!=null){try{current.setSettings(initialSettings());}catch(e){current.releaseRenderer();}if(displayObserved&&current.canAcceptBackground()){try{reloadFeed();}catch(e){current.feedReloadFailed();}}if(displayObserved&&current.displayPermitsFrame()){requestForegroundFrame();}}}
}
